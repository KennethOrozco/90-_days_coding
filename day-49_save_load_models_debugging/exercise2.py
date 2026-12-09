import torch
import torch.nn as nn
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

# Train model

torch.manual_seed(42)

model = ModularClassifier(2, [128, 128, 128], 3, 0.1)
parameter_count = sum(p.numel() for p in model.parameters()
                      if p.requires_grad)
optimizer = torch.optim.Adam(
    model.parameters(),
    lr=0.001,
    eps=1e-8,
)
loader = create_loader(noisy_dataset, 32)
checkpoint = train_model(model, loader, optimizer, x_val, y_val, 50)
torch.save(checkpoint, "./checkpoint.pth")

for key, value in checkpoint.items():
    print(f"{key}: {value}")




