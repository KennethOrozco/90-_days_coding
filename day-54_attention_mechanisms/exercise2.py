import torch
import torch.nn.functional as F
from mpmath.math2 import math_sqrt


def calculate_attention_scores(
        queries: torch.Tensor,
        keys: torch.Tensor,
        scale: bool = True
) -> torch.Tensor:
    scores = torch.matmul(queries, keys.transpose(-2, -1))
    if scale:
        scores = scores / math_sqrt(keys.shape[-1])
    return scores

def attention(
        queries: torch.Tensor,
        keys: torch.Tensor,
        values: torch.Tensor,
        scale: bool = True
) -> tuple[torch.Tensor, torch.Tensor]:
    attention_scores = calculate_attention_scores(queries, keys, scale)
    attention_weights = torch.softmax(attention_scores, dim=-1)
    output = torch.matmul(attention_weights, values)
    return output, attention_weights

queries = torch.tensor([
    [1.0, 0.0],
    [0.0, 1.0],
    [1.0, 1.0],
    [0.0, 0.0],
    [3.0, 0.0],
])

keys = torch.tensor([
    [1.0, 0.0],
    [0.0, 1.0],
    [1.0, 1.0],
])

values = torch.tensor([
    [10.0, 0.0],
    [0.0, 10.0],
    [5.0, 5.0],
])

# Print scaled and unscaled score matrices and their shapes

scaled = calculate_attention_scores(queries, keys, scale=True)

print("Scaled Matrix\n", scaled)

print("Scaled shape: ", scaled.shape)

unscaled = calculate_attention_scores(queries, keys, scale=False)

print("Unscaled shape: ", unscaled.shape)

print("Unscaled Matrix\n", unscaled)

output, weights = attention(queries, keys, values)

# Print attention weights and shape

print("Weight Matrix\n", weights)

print("Weight shape: ", weights.shape)

# Print attention output and shape

print("Output Matrix\n", output)
print("Output shape: ", output.shape)

print("Sum of the attention weights for each query: ", weights.sum(dim=-1))

torch.manual_seed(42)

random_queries = torch.randn(4, 8)
random_keys = torch.randn(6, 8)
random_values = torch.randn(6, 12)

random_output, random_weights = attention(random_queries, random_keys, random_values)

print(f"\n{'Tensor':<20}Shape")
for name, tensor in [
    ("Queries", random_queries),
    ("Keys", random_keys),
    ("Values", random_values),
    ("Attention scores", calculate_attention_scores(random_queries, random_keys)),
    ("Attention weights", random_weights),
    ("Output", random_output),
]:
    print(f"{name:<20}{tuple(tensor.shape)}")

row_sums = random_weights.sum(dim=-1)
print("Row sums:", row_sums)
torch.testing.assert_close(row_sums, torch.ones_like(row_sums))
print("PASS: Every attention weight row sums to approximately 1.")





# Compare both scaled outputs with PyTorch's default scaled dot-product attention.
for dataset, q, k, v, custom_output in [
    ("Fixed", queries, keys, values, output),
    ("Random", random_queries, random_keys, random_values, random_output),
]:
    builtin_output = F.scaled_dot_product_attention(q, k, v)
    matches = torch.allclose(custom_output, builtin_output, atol=1e-6)
    max_diff = (custom_output - builtin_output).abs().max().item()

    print(f"\n{dataset} dataset")
    print("Custom output shape:", tuple(custom_output.shape))
    print("Built-in output shape:", tuple(builtin_output.shape))
    print("Outputs match (atol=1e-6):", matches)
    print("Maximum absolute difference:", max_diff)
