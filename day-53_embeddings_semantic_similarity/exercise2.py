import pandas as pd
from sentence_transformers import SentenceTransformer
import numpy as np
from exercise1 import *

def calculate_similarity_matrix(
        embeddings: np.ndarray,
) -> np.ndarray:
    matrix = np.zeros((len(embeddings), len(embeddings)))
    for i in range(len(embeddings)):
        for j in range(len(embeddings)):
            matrix[i][j] = cosine_similarity(embeddings[i], embeddings[j])
    return matrix


def embedding_metrics(vectors: np.ndarray) -> dict:
    a, b = vectors[:2]
    return {
        "Magnitude of embedding 0": vector_magnitude(a),
        "Magnitude of embedding 1": vector_magnitude(b),
        "Dot product": dot_product(a, b),
        "Cosine similarity": cosine_similarity(a, b),
    }

sentences = [
    "The stock market declined today.",
    "Equity prices fell during the trading session.",
    "Investors are concerned about rising interest rates.",
    "Bananas are rich in potassium.",
    "Eating fruit can improve your health.",
    "Python is a popular programming language.",
    "Software developers write and maintain applications.",
    "The central bank increased borrowing costs.",
]

model = SentenceTransformer("all-MiniLM-L6-v2")
embeddings = model.encode(sentences)

print(len(sentences))
print(embeddings.shape)
print(embeddings.dtype)
print(embeddings[0, : 10])
print(model.device)

pairs = [
    (0, 1),
    (0, 3),
    (2, 7),
    (3, 4),
    (5, 6),
    (0, 5),
]


rows = []
for a, b in pairs:
    embeddings_a = embeddings[a]
    embeddings_b = embeddings[b]
    similarity = cosine_similarity(embeddings_a, embeddings_b)
    rows.append({
        "Sentence A": sentences[a],
        "Sentence B": sentences[b],
        "Cosine similarity": similarity,
    })

df = pd.DataFrame(rows)
print(df.to_string(index=False, float_format="{:.4f}".format))

labels = [
    "Market decline",
    "Equity decline",
    "Interest rates",
    "Bananas",
    "Fruit health",
    "Python",
    "Software development",
    "Borrowing costs",
]

matrix = calculate_similarity_matrix(embeddings)

matrix_df = pd.DataFrame(matrix, index=sentences, columns=labels)

print(matrix_df.to_string(float_format="{:.3f}".format))

normalized_embeddings = model.encode(
    sentences,
    normalize_embeddings=True,
)

comparison_df = pd.DataFrame({
    "Original": embedding_metrics(embeddings),
    "Normalized": embedding_metrics(normalized_embeddings),
})
print("\nEmbedding comparison for sentences 0 and 1")
print(comparison_df.to_string(float_format="{:.8f}".format))

