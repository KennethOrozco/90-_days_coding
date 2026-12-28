import torch
import torch.nn as nn
from mpmath.math2 import math_sqrt
import matplotlib.pyplot as plt

class SelfAttention(nn.Module):
    def __init__(
            self,
            d_model,
            d_k: int,
            d_v: int,
    ):
        super(SelfAttention, self).__init__()
        self.query = nn.Linear(d_model, d_k)
        self.key = nn.Linear(d_model, d_k)
        self.value = nn.Linear(d_model, d_v)

    def forward(self, x: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
        q_output = self.query(x)
        k_output = self.key(x)
        v_output = self.value(x)
        output, attention_weights = attention(q_output, k_output, v_output)
        return output, attention_weights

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
torch.manual_seed(42)


tokens = ["The", "cat", "ate", "fish"]

X = torch.randn(4, 6)

d_model = 6
d_k = 4
d_v = 4

print("Input embeddings:\n", X)
print("Input shape:", X.shape)

# Create three independent nn.Linear layers for query, key, value

query_layer = nn.Linear(d_model, d_k, bias=False)
key_layer = nn.Linear(d_model, d_k, bias=False)
value_layer = nn.Linear(d_model, d_v, bias=False)

query_output = query_layer(X)
key_output = key_layer(X)
value_output = value_layer(X)

# Print the input embeddings Q, K, V, and their shapes

print("Query:\n", query_output)
print("Key:\n", key_output)
print("Value:\n", value_output)

print("Query output shape:", query_output.shape)
print("Key output shape:", key_output.shape)
print("Value output shape:", value_output.shape)

# Initiate model

model = SelfAttention(
    d_model=6,
    d_k=4,
    d_v=4,
)

output, attention_weights = model(X)

print("Output:\n", output)

print("Output shape:", output.shape)

print("Attention weights:\n", attention_weights)

print("Attention weights shape:", attention_weights.shape)

print("Sum of attention weights:", torch.sum(attention_weights, dim=-1))

weights = attention_weights.detach().cpu().numpy()
fig, ax = plt.subplots(figsize=(6, 5), constrained_layout=True)
heatmap = ax.imshow(weights, cmap="Blues", vmin=0)
ax.set_xticks(range(len(tokens)), labels=tokens)
ax.set_yticks(range(len(tokens)), labels=tokens)
ax.set_xlabel("Key tokens")
ax.set_ylabel("Query tokens")
ax.set_title("Self-attention weights")

for row, query_weights in enumerate(weights):
    for col, weight in enumerate(query_weights):
        color = "white" if heatmap.norm(weight) > 0.6 else "black"
        ax.text(col, row, f"{weight:.3f}", ha="center", va="center", color=color)

fig.colorbar(heatmap, ax=ax, label="Attention weight")

target = torch.randn(4, 4)
criterion = nn.MSELoss()
optimizer = torch.optim.Adam(
    model.parameters(),
    lr=0.01,
)

projections = {"Query": model.query, "Key": model.key, "Value": model.value}
original_weights = {
    name: layer.weight.detach().clone() for name, layer in projections.items()
}

optimizer.zero_grad()
prediction, _ = model(X)
loss_before = criterion(prediction, target)
loss_before.backward()

gradient_norms = {
    name: layer.weight.grad.norm().item() for name, layer in projections.items()
}
optimizer.step()

print(f"{'Projection':<12} {'Gradient norm':>14}  Weights changed?")
for name, layer in projections.items():
    changed = not torch.equal(original_weights[name], layer.weight)
    print(f"{name:<12} {gradient_norms[name]:>14.6f}  {'Yes' if changed else 'No'}")

with torch.no_grad():
    updated_prediction, _ = model(X)
    loss_after = criterion(updated_prediction, target)

print(f"Loss before step: {loss_before.item():.6f}")
print(f"Loss after step:  {loss_after.item():.6f}")

plt.show()
