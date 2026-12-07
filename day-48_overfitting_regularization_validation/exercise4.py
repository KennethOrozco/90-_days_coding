import torch
import torch.nn as nn
from torch.utils.data import TensorDataset, DataLoader
import matplotlib.pyplot as plt
import time
import copy
import math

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
    patience: int | None = None,
    min_delta: float = 0.0
) -> dict:
    criterion = nn.CrossEntropyLoss()
    optimizer_steps = 0
    completed_epochs = 0
    loss_history = []
    val_loss_history = []
    val_acc_history = []
    diverged = False
    early_stopped = False
    best_val_loss = float("inf")
    best_epoch = None
    best_state = None
    epochs_without_improvement = 0
    start = time.perf_counter()
    for epoch in range(epochs):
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
            optimizer_steps += 1
        if diverged:
            break
        epoch_loss = running_loss/len(loader.dataset)
        loss_history.append(epoch_loss)
        completed_epochs += 1
        model.eval()
        with torch.no_grad():
            val_logits = model(x_val)
            val_loss = criterion(val_logits, y_val)
            if not torch.isfinite(val_loss).item():
                print("Non-finite loss detected")
                diverged = True
                break
            val_pred = torch.argmax(val_logits, dim=1)
            val_acc = (val_pred == y_val).float().mean().item()
            val_loss_history.append(val_loss.item())
            val_acc_history.append(val_acc)
            if val_loss < best_val_loss - min_delta:
                best_val_loss = val_loss.item()
                best_epoch = epoch + 1
                best_state = copy.deepcopy(model.state_dict())
                epochs_without_improvement = 0
            else:
                if patience:
                    epochs_without_improvement += 1
                    if epochs_without_improvement == patience:
                        early_stopped = True
                        break
    end = time.perf_counter()
    return {
        "loss_history": loss_history,
        "val_loss_history": val_loss_history,
        "best_val_loss": best_val_loss,
        "best_epoch": best_epoch,
        "best_state": best_state,
        "val_accuracy_history": val_acc_history,
        "final_loss": loss_history[-1] if loss_history else float("nan"),
        "optimizer_steps": optimizer_steps,
        "training_time": end - start,
        "diverged": diverged,
        "early_stopped": early_stopped,
        "completed_epochs": completed_epochs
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
            "loss": loss.item(),
            "accuracy": accuracy
        }

import math


def report_summary(
    training_results: dict,
    eval_noisy: dict | None,
    eval_clean: dict | None,
    parameter_count: int,
    restored_val_loss: float | None = None,
    restored_val_acc: float | None = None
) -> None:

    completed_epochs = training_results["completed_epochs"]
    diverged = training_results["diverged"]
    early_stopped = training_results["early_stopped"]

    loss_history = training_results["loss_history"]
    val_loss_history = training_results["val_loss_history"]
    val_acc_history = training_results["val_accuracy_history"]

    best_epoch = training_results.get("best_epoch")
    best_val_loss = training_results.get("best_val_loss")
    best_state = training_results.get("best_state")

    print("\n" + "=" * 50)
    print("TRAINING SUMMARY")
    print("=" * 50)

    # General information
    print(f"Parameter count:    {parameter_count:,}")
    print(f"Completed epochs:   {completed_epochs}")
    print(f"Optimizer steps:    {training_results['optimizer_steps']}")
    print(f"Training time:      {training_results['training_time']:.2f}s")
    print(f"Diverged:           {diverged}")
    print(f"Early stopped:      {early_stopped}")

    if diverged:
        print("\nWarning: Training diverged.")

    # Training history
    print("\n--- Training History ---")

    if loss_history:
        target_epochs = [1, 10, 50, 100, 200, 300, 500]

        for epoch in target_epochs:
            if epoch <= len(loss_history):
                print(f"Epoch {epoch:3d} loss: {loss_history[epoch - 1]:.4f}")

        print(f"Last completed epoch loss: {loss_history[-1]:.4f}")
    else:
        print("No completed training epochs.")

    # Training evaluation
    print("\n--- Training Evaluation ---")

    if eval_noisy is not None:
        print(f"Noisy train accuracy: {eval_noisy['accuracy']:.2%}")
    else:
        print("Noisy train evaluation unavailable.")

    if eval_clean is not None:
        print(f"Clean train accuracy: {eval_clean['accuracy']:.2%}")
    else:
        print("Clean train evaluation unavailable.")

    # Validation history
    print("\n--- Validation History ---")

    if val_loss_history:
        print(f"Last recorded val loss: {val_loss_history[-1]:.4f}")
    else:
        print("Validation loss unavailable.")

    if val_acc_history:
        print(f"Last recorded val acc:  {val_acc_history[-1]:.2%}")
    else:
        print("Validation accuracy unavailable.")

    # Best checkpoint
    print("\n--- Best Checkpoint ---")

    if best_state is not None:
        print(f"Best epoch:    {best_epoch}")
        print(f"Best val loss: {best_val_loss:.4f}")
    else:
        print("No valid checkpoint available.")

    # Restored model evaluation
    print("\n--- Restored Model ---")

    if restored_val_loss is not None:
        print(f"Restored val loss: {restored_val_loss:.4f}")
    else:
        print("Restored validation loss unavailable.")

    if restored_val_acc is not None:
        print(f"Restored val acc:  {restored_val_acc:.2%}")
    else:
        print("Restored validation accuracy unavailable.")

    if (
        best_state is not None
        and best_val_loss is not None
        and restored_val_loss is not None
    ):
        verified = math.isclose(
            float(best_val_loss),
            restored_val_loss,
            rel_tol=1e-5,
            abs_tol=1e-6
        )

        print(f"Checkpoint verified: {verified}")
    else:
        print("Checkpoint verification unavailable.")

    print("=" * 50)
    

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

# Train models using different patience values 

patience_values = [None, 20, 50]

results = {}

for patience in patience_values:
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
    training_results = train_model(model, loader, optimizer, x_val, y_val, 500, patience, 0.0)
    diverged = training_results["diverged"]
    noisy_train_evaluation = evaluate_model(model, x_train, y_train_noisy) if not diverged else None    # Evaluate noisy train data
    clean_train_evaluation = evaluate_model(model, x_train, y_train) if not diverged else None    # Evaluate the clean train data
    if training_results["best_state"] is not None:
        model.load_state_dict(training_results["best_state"])
        restored_val_evaluation = evaluate_model(model, x_val, y_val)
    results[patience] = {
        "training_results": training_results,
        "noisy_train_evaluation": noisy_train_evaluation,
        "clean_train_evaluation": clean_train_evaluation,
        "parameter_count": parameter_count,
        "restored_val_loss": restored_val_evaluation["loss"] if  training_results["best_state"]  else None,
        "restored_val_acc": restored_val_evaluation["accuracy"] if  training_results["best_state"] else None,
    }

#  Print report and plot training and validation graph.

from random import sample

validation_colors = sample(list(plt.get_cmap("tab10").colors), k=len(results))
validation_line_styles = ("-", "--", "-.", ":")

for index, (patience, model_data) in enumerate(results.items()):
    training_results = model_data["training_results"]
    print(f"Model evaluation (early stopping patience = {patience} epochs)")
    report_summary(training_results, model_data["noisy_train_evaluation"], model_data["clean_train_evaluation"], model_data["parameter_count"], model_data["restored_val_loss"], model_data["restored_val_acc"])
    validation_losses = training_results["val_loss_history"]
    plt.plot(
        range(1, len(validation_losses) + 1),
        validation_losses,
        color=validation_colors[index],
        linestyle=validation_line_styles[index % len(validation_line_styles)],
        label=f"Patience = {patience}",
    )

plt.title(f"Model validation loss history")
plt.xlabel("Epochs")
plt.ylabel("Validation loss")
plt.legend()
plt.show()




