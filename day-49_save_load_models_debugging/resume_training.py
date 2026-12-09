import matplotlib.pyplot as plt
import torch
import torch.nn as nn
from pathlib import Path
from torch.utils.data import TensorDataset, DataLoader
import copy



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
        epochs: int
) -> dict:
    criterion = nn.CrossEntropyLoss()
    loss_history = []
    val_loss_history = []
    val_acc_history = []
    diverged = False
    for _ in range(epochs):
        model.train()
        running_loss = 0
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
            val_acc = (val_pred == y_val).float().mean().item()
            loss_history.append(epoch_loss)
            val_loss_history.append(val_loss.item())
            val_acc_history.append(val_acc)
    return {
        "model_state": copy.deepcopy(model.state_dict()),
        "optimizer_state": copy.deepcopy(optimizer.state_dict()),
        "completed_epochs": len(loss_history),
        "loss_history": loss_history,
        "val_loss_history": val_loss_history,
        "val_acc_history": val_acc_history,
    }
def evaluate_model(
        model: nn.Module,
        x: torch.Tensor,
        y: torch.Tensor
) -> dict:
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


def combine_training_results(initial_checkpoint: dict, resumed_result: dict) -> dict:
    return {
        "loss_history": initial_checkpoint["loss_history"] + resumed_result["loss_history"],
        "val_loss_history": initial_checkpoint["val_loss_history"] + resumed_result["val_loss_history"],
        "val_acc_history": initial_checkpoint["val_acc_history"] + resumed_result["val_acc_history"],
        "completed_epochs": initial_checkpoint["completed_epochs"] + resumed_result["completed_epochs"],
    }


def print_training_report(training_result: dict, initial_checkpoint: dict, total_epochs: int) -> None:
    metrics = (
        ("Starting validation loss", initial_checkpoint["val_loss_history"], ".4f"),
        ("Starting validation accuracy", initial_checkpoint["val_acc_history"], ".2%"),
        ("Final training loss", training_result["loss_history"], ".4f"),
        ("Final validation accuracy", training_result["val_acc_history"], ".2%"),
        ("Final validation loss", training_result["val_loss_history"], ".4f"),
    )
    for label, history, precision in metrics:
        value = format(history[-1], precision) if history else "N/A"
        print(f"{label}: {value}")
    print(f"Total completed epochs: {total_epochs}")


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


# Training dataset
torch.manual_seed(42)

x_train = (torch.rand(200, 2) * 6) - 3
y_train = generate_labels(x_train)

# Validation dataset
torch.manual_seed(100)

x_val = (torch.rand(1000, 2) * 6) - 3
y_val = generate_labels(x_val)

# Testing dataset
torch.manual_seed(200)

x_test = (torch.rand(1000, 2) * 6) - 3
y_test = generate_labels(x_test)

# Create a y label with noise

torch.manual_seed(300)

y_train_noisy = add_label_noise(
    y_train,
    noise_fraction=0.2,
    num_classes=len(torch.unique(y_train))
)

# Create loader with the noisy labels

noisy_dataset = TensorDataset(x_train, y_train_noisy)

# Load training point

checkpoint = torch.load(Path(__file__).with_name("checkpoint.pth"),
                        map_location=torch.device("cpu"),
                        weights_only=True)

model_a = ModularClassifier(2, [128, 128, 128], 3, 0.1)
model_a.load_state_dict(checkpoint["model_state"])
optimizer_a = torch.optim.Adam(model_a.parameters(), lr=0.001)
optimizer_a.load_state_dict(checkpoint["optimizer_state"])
model_a_evaluation = evaluate_model(model_a, x_val, y_val)
for key, value in model_a_evaluation.items():
    print(f"{key}: {value}")

model_b = copy.deepcopy(model_a)
optimizer_b = torch.optim.Adam(model_b.parameters(), lr=optimizer_a.param_groups[0]["lr"])
completed_epochs = checkpoint["completed_epochs"]

loader_a = create_loader(noisy_dataset, 32)
loader_b = create_loader(noisy_dataset, 32)

torch.manual_seed(42)
model_a_checkpoint = train_model(model_a, loader_a, optimizer_a, x_val, y_val, 50)
torch.manual_seed(42)
model_b_checkpoint = train_model(model_b, loader_b, optimizer_b, x_val, y_val, 50)

# Combine the histories

model_a_combined = combine_training_results(checkpoint, model_a_checkpoint)
model_b_combined = combine_training_results(checkpoint, model_b_checkpoint)

print("Model A Report")
print_training_report(model_a_combined, checkpoint, total_epochs=model_a_combined["completed_epochs"])
print("Model B Report")
print_training_report(model_b_combined, checkpoint, total_epochs=model_b_combined["completed_epochs"])

model_data = [model_a_combined, model_b_combined]

labels = ["Model A", "Model B"]

for model, label in zip(model_data, labels):
    plt.plot(range(1, len(model["val_loss_history"]) + 1), model["val_loss_history"], label=label)

plt.title("Validation Loss History")
plt.xlabel("Epochs")
plt.ylabel("Validation Loss")
plt.legend()
plt.show()
