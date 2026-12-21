import math

import pandas as pd

def dot_product(
        a: list[float],
        b: list[float],
) -> float:
    return sum(a * b for a, b in zip(a, b))

def vector_magnitude(
        vector: list[float],
) -> float:
    return math.sqrt(sum(a ** 2 for a in vector))

def euclidean_distance(
        a: list[float],
        b: list[float],
) -> float:
    return math.sqrt(sum(((a - b) ** 2) for a, b in zip(a, b)))

def cosine_similarity(
        a: list[float],
        b: list[float],
) -> float:
    magnitude_a = vector_magnitude(a)
    magnitude_b = vector_magnitude(b)
    if magnitude_a == 0 or magnitude_b == 0:
        return 0
    return dot_product(a, b) / (magnitude_a  * magnitude_b)

def rank_embeddings(
        query: list[float],
        embeddings: dict[str, list[float]],
) -> list[tuple[str, float]]:
    similarities = []
    for embedding in embeddings:
        similarity = cosine_similarity(query, embeddings[embedding])
        similarities.append((embedding, similarity))
    return sorted(similarities, key=lambda x: x[1], reverse=True)


a = [1, 2, 3]
b = [2, 1, 4]

print(dot_product(a, b))
print(vector_magnitude([3, 4]))
print(euclidean_distance([0, 0], [3, 4]))

test_pairs = [
    ([1, 0], [1, 0]),
    ([1, 0], [0, 1]),
    ([1, 0], [-1, 0]),
    ([1, 2], [10, 20]),
    ([0, 0], [1, 2]),
]

for pair in test_pairs:
    print(cosine_similarity(pair[0], pair[1]))

embeddings = {
    "stock":      [0.9, 0.8, 0.1],
    "investment": [0.85, 0.9, 0.1],
    "trading":    [0.95, 0.7, 0.15],
    "banana":     [0.1, 0.1, 0.95],
    "apple":      [0.15, 0.1, 0.9],
    "orange":     [0.1, 0.2, 0.85],
    "computer":   [0.2, 0.8, 0.5],
}

queries = {
    "financial": [0.9, 0.85, 0.1],
    "fruit": [0.1, 0.15, 0.9],
    "technology": [0.2, 0.85, 0.5],
}

for query in queries:
    rankings = rank_embeddings(queries[query], embeddings)
    print("Text: ", query)
    for index, (string, score) in enumerate(rankings[:3], start=1):
        print(f"Rank {index} - {string}: {score}")
    print("\n")


query = [1, 2]

vectors = {
    "A": [1, 2],
    "B": [10, 20],
    "C": [2, 1],
    "D": [-1, -2],
    "E": [0, 0],
}

rows = []
for name, vector in vectors.items():
    rows.append({
        "Vector": name,
        "Dot product": dot_product(query, vector),
        "Cosine similarity": cosine_similarity(query, vector),
        "Euclidean distance": euclidean_distance(query, vector),
    })

df = pd.DataFrame(rows)
print(df.to_string(index=False))
