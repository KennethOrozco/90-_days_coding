import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sentence_transformers import SentenceTransformer

def build_tfidf_index(
        documents: list[dict],
):
    vectorizer = TfidfVectorizer(stop_words='english')
    texts = [document["text"] for document in documents]
    vectors = vectorizer.fit_transform(texts)
    return vectors, vectorizer


def build_document_index(
    documents: list[dict],
    model: SentenceTransformer,
) -> np.ndarray:
    texts = [document["text"] for document in documents]
    return model.encode(texts, normalize_embeddings=True)

def semantic_search(
        query: str,
        documents: list[dict],
        document_embeddings: np.ndarray,
        model: SentenceTransformer,
        top_k: int = 3,
        min_similarity: float | None = None,
) -> list[dict]:
    query_embeddings = model.encode(query, normalize_embeddings=True)
    similarity_values = []
    for document, embedding in zip(documents, document_embeddings):
        similarity = cosine_similarity([embedding], [query_embeddings]).item()
        similarity_values.append({"id": document["id"], "category": document["category"], "text": document["text"], "similarity": similarity})
    sorted_similarity_values = sorted(similarity_values, key=lambda x: x["similarity"], reverse=True)
    top_k_values = sorted_similarity_values[:top_k]
    if min_similarity is None:
        return top_k_values
    return [value for value in top_k_values if value["similarity"] >= min_similarity]

def tfidf_search(
        query: str,
        documents: list[dict],
        document_matrix,
        vectorizer: TfidfVectorizer,
        top_k: int = 3,
        min_similarity: float | None = None,
) -> list[dict]:
    query_tfidf = vectorizer.transform([query])
    similarity_values = []
    for document, embedding in zip(documents, document_matrix):
        calculated_similarity = cosine_similarity(embedding.reshape(1, -1), query_tfidf).item()
        similarity_values.append({"id": document["id"], "category": document["category"], "text": document["text"], "similarity": calculated_similarity})
    sorted_similarity_values = sorted(similarity_values, key=lambda x: x["similarity"], reverse=True)
    top_k_values = sorted_similarity_values[:top_k]
    if min_similarity is None:
        return top_k_values
    return [value for value in top_k_values if value["similarity"] >= min_similarity]




model = SentenceTransformer("all-MiniLM-L6-v2")

documents = [
    {
        "id": 1,
        "category": "finance",
        "text": "Diversification reduces investment risk by spreading capital across different assets."
    },
    {
        "id": 2,
        "category": "finance",
        "text": "Stop-loss orders help traders limit potential losses when market prices move against them."
    },
    {
        "id": 3,
        "category": "finance",
        "text": "Rising interest rates can increase borrowing costs and affect stock valuations."
    },
    {
        "id": 4,
        "category": "finance",
        "text": "Compound interest allows investment returns to generate additional returns over time."
    },
    {
        "id": 5,
        "category": "programming",
        "text": "Python dictionaries store information as key-value pairs."
    },
    {
        "id": 6,
        "category": "programming",
        "text": "Unit tests verify that individual software components behave as expected."
    },
    {
        "id": 7,
        "category": "programming",
        "text": "APIs allow different software applications to communicate and exchange information."
    },
    {
        "id": 8,
        "category": "artificial intelligence",
        "text": "Neural networks learn patterns by adjusting their parameters during training."
    },
    {
        "id": 9,
        "category": "artificial intelligence",
        "text": "Overfitting occurs when a model learns training data too closely and struggles with unseen examples."
    },
    {
        "id": 10,
        "category": "artificial intelligence",
        "text": "Embeddings represent information as numerical vectors that capture learned relationships."
    },
    {
        "id": 11,
        "category": "nutrition",
        "text": "Soluble fiber found in oats and beans can help reduce LDL cholesterol."
    },
    {
        "id": 12,
        "category": "nutrition",
        "text": "Protein supports muscle repair and recovery after physical exercise."
    },
]
semantic_index = build_document_index(documents, model)
tfidf_index, tfidf_vectorizer = build_tfidf_index(documents)

print("Semantic index shape: ", semantic_index.shape)
print("TF-IDF index shape: ", tfidf_index.shape)

test_cases = [
    {
        "query": "Diversification reduces investment risk",
        "expected_id": 1,
        "type": "keyword",
    },
    {
        "query": "Python dictionaries key-value pairs",
        "expected_id": 5,
        "type": "keyword",
    },
    {
        "query": "LDL cholesterol soluble fiber",
        "expected_id": 11,
        "type": "keyword",
    },
    {
        "query": "How can I protect my money from trading losses?",
        "expected_id": 2,
        "type": "semantic",
    },
    {
        "query": "How do I check if my code works correctly?",
        "expected_id": 6,
        "type": "semantic",
    },
    {
        "query": "Why does my model perform poorly on new data?",
        "expected_id": 9,
        "type": "semantic",
    },
    {
        "query": "How can my savings grow faster over many years?",
        "expected_id": 4,
        "type": "semantic",
    },
    {
        "query": "How do two applications share data?",
        "expected_id": 7,
        "type": "semantic",
    },
]


rows = []
hits_at_3 = {"TF-IDF": 0, "Semantic": 0}
for case in test_cases:
    query = case["query"]
    results = {
        "TF-IDF": tfidf_search(query, documents, tfidf_index, tfidf_vectorizer, top_k=3),
        "Semantic": semantic_search(query, documents, semantic_index, model, top_k=3),
    }
    row = {"Query": query, "Type": case["type"], "Expected ID": case["expected_id"]}
    for method, matches in results.items():
        row[f"{method} top-1 ID"] = matches[0]["id"]
        row[f"{method} top-1 score"] = matches[0]["similarity"]
        if any(match["id"] == case["expected_id"] for match in matches):
            hits_at_3[method] += 1
    rows.append(row)

comparison = pd.DataFrame(rows)
print(comparison.to_string(index=False, float_format="{:.4f}".format))

metrics = pd.DataFrame([
    {
        "Method": method,
        "Top-1 accuracy": (comparison[f"{method} top-1 ID"] == comparison["Expected ID"]).mean(),
        "Hit rate@3": hits / len(test_cases),
    }
    for method, hits in hits_at_3.items()
])
print(metrics.to_string(index=False, float_format="{:.4f}".format))

expected_ids = [1, 5, 9, 4, 7]

retrieved_ids = [
    [1, 3, 2],
    [6, 5, 8],
    [2, 3, 9],
    [4, 1, 6],
    [8, 2, 3],
]



