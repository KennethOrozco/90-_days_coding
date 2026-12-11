import math
import torch
import torch.nn as nn
from torch.utils.data import TensorDataset, DataLoader
import copy
import time

class ModularClassifier(nn.Module):
    def __init__(self, in_features: int, hidden_dims: list[int], num_classes: int, dropout_p: float = 0.0):
        super().__init__()
        layers = [nn.Flatten()]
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


def load_model(path, device):
    checkpoint = torch.load(
        path,
        map_location="cpu",
        weights_only=True,
    )
    if "model_config" in checkpoint:
        model = ModularClassifier(**checkpoint["model_config"])
        state = checkpoint["model_state"]
    else:
        # Older files store only the state dict, in layer order.
        state = checkpoint
        weights = [w for name, w in state.items() if name.endswith(".weight")]
        model = ModularClassifier(
            in_features=weights[0].shape[1],
            hidden_dims=[w.shape[0] for w in weights[:-1]],
            num_classes=weights[-1].shape[0],
        )
    model.load_state_dict(state)
    return model.to(device).eval()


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
        loader: DataLoader
) -> dict:
    criterion = nn.CrossEntropyLoss(reduction="sum")
    device = next(model.parameters(), torch.empty(0)).device
    total_loss = 0.0
    correct = total = 0
    model.eval()
    with torch.no_grad():
        for batch_x, batch_y in loader:
            batch_x, batch_y = batch_x.to(device), batch_y.to(device)
            logits = model(batch_x)
            total_loss += criterion(logits, batch_y).item()
            correct += (logits.argmax(dim=1) == batch_y).sum().item()
            total += len(batch_y)
    if not total:
        raise ValueError("Evaluation loader yielded no samples")
    return {"loss": total_loss / total, "accuracy": correct / total}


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


def train_model(
        model: nn.Module,
        loader: DataLoader,
        optimizer: torch.optim.Optimizer,
        val_loader: DataLoader,
        epochs: int,
        device: torch.device | str | None = None,
        patience: int | None = None,
        min_delta: float | None = None,
) -> dict:
    """Restore the lowest validation loss, including the initial model at epoch 0.

    Run all epochs unless training diverges or early stopping is enabled.
    Set patience to stop after that many epochs without a validation loss
    drop greater than min_delta (default 0). Without patience, min_delta
    is ignored. Training time includes epoch validation and checkpoint saves,
    excluding initial evaluation and final restoration.
    """
    if min_delta is None:
        min_delta = 0.0
    if patience is not None:
        if patience < 1:
            raise ValueError("patience must be positive")
        if min_delta < 0 or not math.isfinite(min_delta):
            raise ValueError("min_delta must be finite and nonnegative")

    # Moving parameters after optimizer construction can invalidate its references.

    model_device = next(model.parameters()).device
    device = model_device if device is None else torch.device(device)
    if device.type == "cuda" and device.index is None:
        device = torch.device("cuda", torch.cuda.current_device())
    if model_device != device:
        raise ValueError("Move the model to the requested device before creating the optimizer")
    criterion = nn.CrossEntropyLoss()
    loss_history, train_acc_history = [], []
    val_loss_history, val_acc_history = [], []

    def checkpoint():
        return copy.deepcopy(model.state_dict()), copy.deepcopy(optimizer.state_dict())

    initial = evaluate_model(model, val_loader)
    initial_loss, initial_acc = initial["loss"], initial["accuracy"]
    del initial
    diverged = not math.isfinite(initial_loss)
    best_loss = reference_loss = initial_loss
    best_epoch = 0
    best_model, best_optimizer = checkpoint()
    latest_model, latest_optimizer = best_model, best_optimizer
    stale_epochs = 0

    if device.type == "cuda":
        torch.cuda.synchronize(device)
    start = time.perf_counter()
    for epoch in range(1, epochs + 1):
        if diverged:
            break
        model.train()
        running_loss = 0.0
        correct = total = 0
        for batch_x, batch_y in loader:
            batch_x, batch_y = batch_x.to(device), batch_y.to(device)
            optimizer.zero_grad()
            logits = model(batch_x)
            loss = criterion(logits, batch_y)
            batch_loss = loss.item()
            if not math.isfinite(batch_loss):
                diverged = True
                break
            loss.backward()
            optimizer.step()
            running_loss += batch_loss * len(batch_y)
            correct += (logits.argmax(dim=1) == batch_y).sum().item()
            total += len(batch_y)

        if diverged:
            break
        if not total:
            raise ValueError("Training loader yielded no samples")


        validation = evaluate_model(model, val_loader)
        val_loss, val_acc = validation["loss"], validation["accuracy"]
        del validation
        if not math.isfinite(val_loss):
            diverged = True
            break
        loss_history.append(running_loss / total)
        train_acc_history.append(correct / total)
        val_loss_history.append(val_loss)
        val_acc_history.append(val_acc)

        # Only advance the resume point once the epoch has valid metrics.
        latest_model, latest_optimizer = checkpoint()
        if val_loss < best_loss:
            best_loss, best_epoch = val_loss, epoch
            best_model, best_optimizer = latest_model, latest_optimizer
        if patience is None:
            continue
        if val_loss < reference_loss - min_delta:
            reference_loss = val_loss
            stale_epochs = 0
        else:
            stale_epochs += 1
            if stale_epochs >= patience:
                break

    if device.type == "cuda":
        torch.cuda.synchronize(device)
    training_time = time.perf_counter() - start
    model.load_state_dict(best_model)
    optimizer.load_state_dict(copy.deepcopy(best_optimizer))
    model.eval()
    return {
        "device": str(device),
        "training_time": training_time,
        "parameter_count": sum(p.numel() for p in model.parameters()),
        "trainable_parameter_count": sum(p.numel() for p in model.parameters() if p.requires_grad),
        "model_state": best_model,
        "optimizer_state": best_optimizer,
        "latest_model_state": latest_model,
        "latest_optimizer_state": latest_optimizer,
        "completed_epochs": len(loss_history),
        "diverged": diverged,
        "stopped_early": patience is not None and stale_epochs >= patience,
        "best_epoch": best_epoch,
        "best_val_loss": best_loss,
        "initial_val_loss": initial_loss,
        "initial_val_acc": initial_acc,
        "loss_history": loss_history,
        "train_acc_history": train_acc_history,
        "val_loss_history": val_loss_history,
        "val_acc_history": val_acc_history,
        "final_training_loss": loss_history[-1] if loss_history else None,
        "final_val_loss": val_loss_history[-1] if val_loss_history else None,
        "final_val_acc": val_acc_history[-1] if val_acc_history else None,
    }


def combine_training_results(initial_checkpoint: dict, resumed_result: dict) -> dict:
    return {
        "loss_history": initial_checkpoint["loss_history"] + resumed_result["loss_history"],
        "train_acc_history": initial_checkpoint["train_acc_history"] + resumed_result["train_acc_history"],
        "val_loss_history": initial_checkpoint["val_loss_history"] + resumed_result["val_loss_history"],
        "val_acc_history": initial_checkpoint["val_acc_history"] + resumed_result["val_acc_history"],
        "completed_epochs": initial_checkpoint["completed_epochs"] + resumed_result["completed_epochs"],
    }
