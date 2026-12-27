import numpy as np
import pandas as pd
from sentence_transformers import SentenceTransformer
from exercise1 import cosine_similarity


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
        similarity = cosine_similarity(embedding, query_embeddings)
        similarity_values.append({"id": document["id"], "category": document["category"], "text": document["text"], "similarity": similarity})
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

document_embeddings = build_document_index(documents, model)

print(document_embeddings)
print("Document index count:", len(document_embeddings))
print("Document index shape: ", document_embeddings.shape)
print("Document index dtype: ", document_embeddings.dtype)

queries = [
    "How can I protect my money from trading losses?",
    "How do I check if my code works correctly?",
    "Why does my model perform poorly on new data?",
    "What foods can help lower bad cholesterol?",
    "How can my savings grow faster over many years?",
    "How do two applications share data?",
]

rows = []
for query in queries:
    results = semantic_search(query, documents, document_embeddings, model)
    for rank, result in enumerate(results, start=1):
        rows.append({
            "Query": query,
            "Rank": rank,
            "Document ID": result["id"],
            "Category": result["category"],
            "Similarity Score": result["similarity"],
            "Document Text": result["text"],
        })

results_df = pd.DataFrame(rows)
print(results_df.to_string(index=False))

test_queries = [
    "How can I reduce investment risk?",
    "How can I test my software?",
    "How do I repair a broken refrigerator?",
]

thresholds = [None, 0.3, 0.5, 0.7]

for threshold in thresholds:
    threshold_rows = []
    for query in test_queries:
        results = semantic_search(
            query, documents, document_embeddings, model, min_similarity=threshold
        )
        threshold_rows.append({
            "Query": query,
            "Threshold": threshold,
            "Results returned": len(results),
            "Highest similarity": results[0]["similarity"] if results else None,
            "Document IDs": [result["id"] for result in results],
        })

    threshold_df = pd.DataFrame(threshold_rows)
    print(f"\nmin_similarity = {threshold}")
    print("No matches." if threshold_df.empty else threshold_df.to_string(index=False))




