import math

def dot_product(
        a: list[float],
        b: list[float],
) -> float:
    return sum(a * b for a, b in zip(a, b))

def calculate_attention_scores(
        query: list[float],
        keys: list[list[float]],
        scale: bool = True,
) -> list[float]:
    scores = []
    for key in keys:
        dot_result = dot_product(query, key)
        if scale:
            dot_result = dot_result / math.sqrt(len(key))
        scores.append(dot_result)
    return scores

def softmax(scores: list[float]) -> list[float]:
    max_logit = max(scores)
    exps = [math.exp(z - max_logit) for z in scores]
    total = sum(exps)
    return [e / total for e in exps]

def weighted_sum(
        weights: list[float],
        values: list[list[float]],
) -> list[float]:
    weighted_values = []
    for weight, value in zip(weights, values):
        scaled_value = [weight * v for v in value]
        weighted_values.append(scaled_value)
    return [sum(column) for column in zip(*weighted_values)]

def attention(
        query: list[float],
        keys: list[list[float]],
        values: list[list[float]],
        scale: bool = True,
) -> tuple[list[float], list[float]]:
    attention_scores = calculate_attention_scores(query, keys, scale)
    attention_weights = softmax(attention_scores)
    output = weighted_sum(attention_weights, values)
    return output, attention_weights




query = [1.0, 0.0]

keys = [
    [1.0, 0.0],
    [0.0, 1.0],
    [1.0, 1.0],
]

values = [
    [10.0, 0.0],
    [0.0, 10.0],
    [5.0, 5.0],
]

# Print both scaled and unscaled scores

scaled = calculate_attention_scores(query, keys, scale=True)

print("Scaled: ", scaled)

unscaled = calculate_attention_scores(query, keys, scale=False)

print("Unscaled: ", unscaled)

# Implement stable softmax

test_softmax = softmax(scaled)

print("Test softmax: ", test_softmax)

queries = [
    [1.0, 0.0],
    [0.0, 1.0],
    [1.0, 1.0],
    [0.0, 0.0],
    [3.0, 0.0],
]

print(f"\n{'Query':<10}{'Weight 1':>10}{'Weight 2':>10}{'Weight 3':>10}  Output vector")
for q in queries:
    output, weights = attention(q, keys, values)
    query_label = f"[{q[0]:g}, {q[1]:g}]"
    weight_columns = "".join(f"{weight:10.4f}" for weight in weights)
    print(f"{query_label:<10}{weight_columns}  [{output[0]:.4f}, {output[1]:.4f}]")



