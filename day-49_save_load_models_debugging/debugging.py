import torch
import torch.nn as nn
from torch.utils.data import TensorDataset, DataLoader

class ModularClassifier(nn.Module):
    def __init__(self, in_features: int, hidden_dims: list[int], num_classes: int, dropout_p: float = 0.0):
        super().__init__()
        layers = []
        current_dim = in_features
        for h_dim in hidden_dims:
            layers.append(nn.Linear(current_dim, h_dim))
            layers.append(nn.ReLU())
            layers.append(nn.Dropout(p=dropout_p))
            current_dim = h_dim
        layers.append(nn.Linear(current_dim, num_classes))
        self.net = nn.Sequential(*layers)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.net(x)

def train_model(
        model: nn.Module,
        loader: DataLoader,
        optimizer: torch.optim.Optimizer,
        epochs: int
) -> dict[str, float]:
    initial_metrics = evaluate_model(model, loader)
    criterion = nn.CrossEntropyLoss()
    diverged = False
    model.train()
    for _ in range(epochs):
        for batch_x, batch_y in loader:
            optimizer.zero_grad()
            logits = model(batch_x)
            loss = criterion(logits, batch_y)
            if not torch.isfinite(loss).item():
                print("Non-finite loss detected")
                diverged = True
                break
            loss.backward()
            optimizer.step()
        if diverged:
            break
    final_metrics = evaluate_model(model, loader)
    return {
        "initial_loss": initial_metrics["loss"],
        "final_training_loss": final_metrics["loss"],
        "final_training_accuracy": final_metrics["accuracy"],
    }

def generate_labels(x: torch.Tensor) -> torch.Tensor:
    distanced_square = x[:, 0] ** 2 + x[:, 1] ** 2
    class_one = (distanced_square > 1) & (distanced_square <= 4)
    class_two = distanced_square > 4
    y = torch.zeros_like(distanced_square, dtype=torch.long)
    y[class_one] = 1
    y[class_two] = 2
    return y


def add_label_noise(
        y: torch.Tensor,
        noise_fraction: float,
        num_classes: int
) -> torch.Tensor:
    y_clone = y.clone()
    corrupted_count = int(len(y_clone) * noise_fraction)
    corrupted_indices = torch.randperm(len(y_clone), device=y.device)[:corrupted_count]
    offset = (torch.randint(1, num_classes, size=(corrupted_count,), device=y.device))
    y_clone[corrupted_indices] = (y_clone[corrupted_indices] + offset) % num_classes
    return y_clone



def inspect_tensor(name: str, tensor: torch.Tensor) -> None:
    print(f"Name: {name}")
    print(f"Shape: {tensor.shape}")
    print(f"Type: {tensor.dtype}")
    print(f"Device: {tensor.device}")
    print("Minimum values: ", tensor.min().item())
    print("Maximum values: ", tensor.max().item())
    print("All values finite: ", torch.isfinite(tensor).all().item())

def inspect_gradients(model: nn.Module) -> None:
    for name, param in model.named_parameters():
        if param.grad is not None:
            if not torch.isfinite(param.grad).all().item():
                print("Non-finite gradients detected")
            else:
                print("Name: ", name)
                print("Gradient norm: ", param.grad.norm().item())
        else:
            print(f"{name} has no gradient")

def evaluate_model(
        model: nn.Module,
        loader: DataLoader
) -> dict:
    x, y = loader.dataset.tensors
    criterion = nn.CrossEntropyLoss()
    model.eval()
    with torch.no_grad():
        logits = model(x)
        loss = criterion(logits, y)
        pred = torch.argmax(logits, dim=1)
        accuracy = (pred == y).float().mean().item()
        return {
            "logits": logits,
            "loss": loss.item(),
            "accuracy": accuracy
        }

# Training dataset
torch.manual_seed(42)

x_train = (torch.rand(200, 2) * 6) - 3
y_train = generate_labels(x_train)

print("\nModel A")
torch.manual_seed(42)
model_a = ModularClassifier(2, [128,128,128], 3, 0)
optimizer_a = torch.optim.Adam(model_a.parameters(), lr=0.001)
a_y_train = y_train.to(torch.float32)
dataset_a = TensorDataset(x_train, a_y_train)
loader_a = DataLoader(dataset_a, batch_size=32)
batch_a = next(iter(loader_a))
batch_x_a, batch_y_a = batch_a
logits_a = model_a(batch_x_a)
criterion = nn.CrossEntropyLoss()
inspect_tensor("Model A input features", batch_x_a)
inspect_tensor("Model A target labels", batch_y_a)
inspect_tensor("Model A logits", logits_a)

try:
    loss_a= criterion(logits_a, batch_y_a)
    inspect_tensor("Model A loss", loss_a)

except RuntimeError as e:
    print(e)
else:
    loss_a.backward()
    optimizer_a.step()

# Model B: inspect a full training step on one batch.
print("\nModel B")
torch.manual_seed(42)
model_b = ModularClassifier(2, [128, 128, 128], 3, 0)
optimizer_b = torch.optim.Adam(model_b.parameters(), lr=0.001)
dataset_b = TensorDataset(x_train, y_train)
loader_b = DataLoader(dataset_b, batch_size=32)
batch_x_b, batch_y_b = next(iter(loader_b))

inspect_tensor("Model B input features", batch_x_b)
inspect_tensor("Model B target labels", batch_y_b)
logits_b = model_b(batch_x_b)
inspect_tensor("Model B logits", logits_b)
loss_b = criterion(logits_b, batch_y_b)
inspect_tensor("Model B loss", loss_b)

optimizer_b.zero_grad()
param_b = next(model_b.parameters())
before_b = param_b.detach().clone()
print("Model B gradients before optimizer.step()")
inspect_gradients(model_b)
optimizer_b.step()
print("Model B gradients after optimizer.step()")
inspect_gradients(model_b)
after_b = param_b.detach()
change_b = (after_b - before_b).norm().item()
print("Param change:  ", change_b)

# Model C: inspect one batch and stop after backpropagation.
print("\nModel C")
torch.manual_seed(42)
model_c = ModularClassifier(2, [128, 128, 128], 3, 0)
optimizer_c = torch.optim.Adam(model_c.parameters(), lr=0.001)
dataset_c = TensorDataset(x_train, y_train)
loader_c = DataLoader(dataset_c, batch_size=32)
batch_x_c, batch_y_c = next(iter(loader_c))

inspect_tensor("Model C input features", batch_x_c)
inspect_tensor("Model C target labels", batch_y_c)
logits_c = model_c(batch_x_c)
inspect_tensor("Model C logits", logits_c)
loss_c = criterion(logits_c, batch_y_c)
inspect_tensor("Model C loss", loss_c)


optimizer_c.zero_grad()
param_c = next(model_c.parameters())
before_c = param_c.detach().clone()
loss_c.backward()
print("Model C gradients after loss.backward()")
inspect_gradients(model_c)
after_c = param_c.detach()
change_c = (after_c - before_c).norm().item()
print("Param change:  ", change_c)


# Model D: run one full training step and measure the parameter updates.
print("\nModel D")
torch.manual_seed(42)
model_d = ModularClassifier(2, [128, 128, 128], 3, 0)
optimizer_d = torch.optim.Adam(model_d.parameters(), lr=0.001)
batch_x_d, batch_y_d = next(iter(loader_c))

optimizer_d.zero_grad()
logits_d = model_d(batch_x_d)
loss_d = criterion(logits_d, batch_y_d)
inspect_tensor("Model D input features", batch_x_d)
inspect_tensor("Model D target labels", batch_y_d)
inspect_tensor("Model D logits", logits_d)
inspect_tensor("Model D loss", loss_d)

inspect_gradients(model_d)
param_d = next(model_d.parameters())
before_d = param_d.detach().clone()
loss_d.backward()
print("Model D gradients before optimizer.step()")
inspect_gradients(model_d)
optimizer_d.step()
print("Model D gradients after optimizer.step()")
inspect_gradients(model_d)
after_d = param_d.detach()
change_d = (after_d - before_d).norm().item()
print("Param change:  ", change_d)


# Tiny dataset overfitting test

torch.manual_seed(42)
x_tiny_train = (torch.rand(32, 2) * 6) - 3
y_tiny_train = generate_labels(x_tiny_train)

torch.manual_seed(42)
model_tiny = ModularClassifier(2, [128, 128, 128], 3, 0)
optimizer_tiny = torch.optim.Adam(model_tiny.parameters(), lr=0.001)
tiny_dataset = TensorDataset(x_tiny_train, y_tiny_train)
loader_tiny = DataLoader(tiny_dataset, batch_size=32)
tiny_results = train_model(model_tiny, loader_tiny, optimizer_tiny, epochs=300)

print("\nTiny dataset overfitting test")
print(f"Initial training loss: {tiny_results['initial_loss']:.6f}")
print(f"Final training loss: {tiny_results['final_training_loss']:.6f}")
print(f"Final training accuracy: {tiny_results['final_training_accuracy']:.2%}")
