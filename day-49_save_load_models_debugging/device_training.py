import torch
import torch.nn as nn
from torch.utils.data import TensorDataset, DataLoader
import time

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


def train_model(
        model: nn.Module,
        loader: DataLoader,
        optimizer: torch.optim.Optimizer,
        x_val: torch.Tensor,
        y_val: torch.Tensor,
        epochs: int,
        device: torch.device
) -> dict:
    criterion = nn.CrossEntropyLoss()
    final_training_loss = None
    final_validation_loss = None
    final_validation_accuracy = None
    diverged = False
    if device.type == "cuda":
        torch.cuda.synchronize(device)
    start = time.perf_counter()
    for _ in range(epochs):
        model.train()
        running_loss = 0
        for batch_x, batch_y in loader:
            batch_x = batch_x.to(device)
            batch_y = batch_y.to(device)
            optimizer.zero_grad()
            logits = model(batch_x)
            loss = criterion(logits, batch_y)
            if not torch.isfinite(loss).item():
                print("Non-finite loss detected")
                diverged = True
                break
            loss.backward()
            optimizer.step()
            running_loss += loss.item() * len(batch_x)
        if diverged:
            break
        epoch_loss = running_loss / len(loader.dataset)
        model.eval()
        with torch.no_grad():
            val_logits = model(x_val)
            val_loss = criterion(val_logits, y_val)
            if not torch.isfinite(val_loss).item():
                print("Non-finite loss detected")
                break
            val_pred = torch.argmax(val_logits, dim=1)
            final_training_loss = epoch_loss
            final_validation_loss = val_loss.item()
            final_validation_accuracy = (val_pred == y_val).float().mean().item()
    if device.type == "cuda":
        torch.cuda.synchronize(device)
    end = time.perf_counter()
    return {
        "device": str(device),
        "training_time": end - start,
        "final_training_loss": final_training_loss,
        "final_validation_loss": final_validation_loss,
        "final_validation_accuracy": final_validation_accuracy,
    }


def create_loader(
        dataset: TensorDataset,
        batch_size: int
) -> DataLoader:
    generator = torch.Generator()
    generator.manual_seed(42)

    return DataLoader(
        dataset,
        batch_size=batch_size,
        shuffle=True,
        generator=generator
    )


def print_report_summary(results: dict) -> None:
    print("\nModel training and validation summary")
    for name, training in results.items():
        print(f"\nModel {name.upper()} ({training['device'].upper()})")
        print(f"  Training time: {training['training_time']:.3f} s")

        final_metrics = (
            ("Final training loss", training["final_training_loss"], ".4f"),
            ("Final validation loss", training["final_validation_loss"], ".4f"),
            ("Final validation accuracy", training["final_validation_accuracy"], ".2%"),
        )
        for label, value, format_spec in final_metrics:
            display_value = "N/A" if value is None else format(value, format_spec)
            print(f"  {label}: {display_value}")


# Training dataset
torch.manual_seed(42)

x_train = (torch.rand(200, 2) * 6) - 3
y_train = generate_labels(x_train)

# Validation dataset
torch.manual_seed(100)

x_val = (torch.rand(1000, 2) * 6) - 3
y_val = generate_labels(x_val)

# Create a y label with noise

torch.manual_seed(300)

y_train_noisy = add_label_noise(
    y_train,
    noise_fraction=0.2,
    num_classes=len(torch.unique(y_train))
)

noisy_dataset = TensorDataset(x_train, y_train_noisy)

# Create a larger training dataset with 20,000 samples.
x_extra = (torch.rand(20_000, 2) * 6) - 3
y_extra_noisy = add_label_noise(generate_labels(x_extra), 0.2, num_classes=3)
large_noisy_dataset = TensorDataset(x_extra, y_extra_noisy)

cuda_available = torch.cuda.is_available()
if cuda_available:
    print("Using GPU")
    print("GPU:", torch.cuda.get_device_name(0))
    print("Device count:", torch.cuda.device_count())
else:
    print("Using CPU")

runs = [
    ("a", "cpu", noisy_dataset, 32, 50),
    ("b", "cuda", noisy_dataset, 32, 50),
    ("c", "cpu", large_noisy_dataset, 256, 10),
    ("d", "cuda", large_noisy_dataset, 256, 10),
]

results = {}
for name, device_type, dataset, batch_size, epochs in runs:
    if device_type == "cuda" and not cuda_available:
        print(f"Skipping model {name}: CUDA is unavailable")
        continue

    device = torch.device(device_type)
    torch.manual_seed(42)
    model = ModularClassifier(2, [128, 128, 128], 3, 0.1).to(device)
    optimizer = torch.optim.Adam(model.parameters(), lr=0.001, eps=1e-8)
    loader = create_loader(dataset, batch_size)
    results[name] = train_model(
        model, loader, optimizer, x_val.to(device), y_val.to(device), epochs, device
    )

print_report_summary(results)

if cuda_available:
    small_dataset_speedup = results["a"]["training_time"] / results["b"]["training_time"]
    large_dataset_speedup = results["c"]["training_time"] / results["d"]["training_time"]

    print("small_dataset_speedup:", small_dataset_speedup)
    if small_dataset_speedup > 1.0:
        print("Gpu was faster than CPU")
    else:
        print("CPU was faster than GPU")

    print("large_dataset_speedup:", large_dataset_speedup)
    if large_dataset_speedup > 1.0:
        print("GPU was faster than CPU")
    else:
        print("CPU was faster than GPU")
