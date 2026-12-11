from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
import torch
import torch.nn as nn
from torch.utils.data import DataLoader, random_split
from torchvision import datasets, transforms

from utils import ModularClassifier, create_loader, evaluate_model, inspect_gradients, inspect_tensor, load_model, train_model

# Download dataset

transform = transforms.ToTensor()

full_train_dataset = datasets.MNIST(
    root="./data",
    train=True,
    download=True,
    transform=transform
)

test_dataset = datasets.MNIST(
    root="./data",
    train=False,
    download=True,
    transform=transform
)

# Split dataset

generator = torch.Generator().manual_seed(42)
train_dataset, val_dataset = random_split(
    full_train_dataset, [50000, 10000], generator=generator
)

# Inspect single batch

print("\nBatch test")
torch.manual_seed(42)
single_batch_model = ModularClassifier(784,[128,128], 10)
single_batch_optimizer = torch.optim.Adam(single_batch_model.parameters(), lr=0.001)
single_batch_loader = create_loader(train_dataset, batch_size=128)
batch = next(iter(single_batch_loader))
batch_x, batch_y = batch
single_batch_optimizer.zero_grad()
logits = single_batch_model(batch_x)
criterion = nn.CrossEntropyLoss()
inspect_tensor("Batch input features", batch_x)
inspect_tensor("Batch target labels", batch_y)
inspect_tensor("Batch logits", logits)
param = next(single_batch_model.parameters())
before = param.detach().clone()
try:
    loss = criterion(logits,batch_y)
    inspect_tensor("Batch loss", loss)
except RuntimeError as e:
    print(e)
else:
    loss.backward()
    print("Model gradients before optimizer.step()")
    inspect_gradients(single_batch_model)
    single_batch_optimizer.step()
    print("Model gradients after optimizer.step()")
    inspect_gradients(single_batch_model)
    after = param.detach()
    change = (after - before).norm().item()
    print("Param change: ", change)

# Train and compare experiments

device = torch.device("cuda:0" if torch.cuda.is_available() else "cpu")
defaults = {
    "seed": 42,
    "model_config": {
        "in_features": 784,
        "hidden_dims": [128, 128],
        "num_classes": 10,
        "dropout_p": 0.0,
    },
    "batch_size": 128,
    "lr": 0.001,
    "epochs": 20,
    "weight_decay": 0.0,
    "patience": None,
}
configs = {
    "Baseline": defaults.copy(),
    "Regularized": {**defaults, "weight_decay": 0.001, "patience": 3},
}

experiments = {}
summary_rows = []
for name, config in configs.items():
    print(f"\n{name} Model")
    torch.manual_seed(config["seed"])
    model = ModularClassifier(**config["model_config"]).to(device)
    optimizer = torch.optim.Adam(model.parameters(), lr=config["lr"], weight_decay=config["weight_decay"])
    train_loader = create_loader(train_dataset, batch_size=config["batch_size"])
    val_loader = DataLoader(val_dataset, batch_size=config["batch_size"], shuffle=False)
    result = train_model(
        model, train_loader, optimizer, val_loader, config["epochs"], device,
        patience=config["patience"],
    )

    # train_model restores the checkpoint with the lowest validation loss.
    result["restored_val_acc"] = evaluate_model(model, val_loader)["accuracy"]
    if name == "Regularized":
        original_model = model
    experiments[name] = {
        "config": config.copy(),
        "result": result,
        "best_model_state": result["model_state"],
    }
    summary_rows.append({
        "model": name,
        "parameter_count": result["parameter_count"],
        "training_time_s": result["training_time"],
        "completed_epochs": result["completed_epochs"],
        "best_epoch": result["best_epoch"],
        "best_val_loss": result["best_val_loss"],
        "restored_val_acc": result["restored_val_acc"],
    })

models_dir = Path(__file__).resolve().parents[1] / "models"
models_dir.mkdir(exist_ok=True)
regularized = experiments["Regularized"]["result"]
model_config = experiments["Regularized"]["config"]["model_config"]
torch.save({
    "model_config": model_config,
    "model_state": regularized["model_state"],
    "best_epoch": regularized["best_epoch"],
}, models_dir / "model.pth")

# load_model rebuilds the classifier from model_config and loads model_state.
reloaded_model = load_model(models_dir / "model.pth", device)
original_model.to(device).eval()

test_loader = DataLoader(test_dataset, batch_size=128, shuffle=False)
images, _ = next(iter(test_loader))
images = images.to(device)

with torch.no_grad():
    original_logits = original_model(images)
    reloaded_logits = reloaded_model(images)

logits_match = torch.allclose(original_logits, reloaded_logits)
print(f"Original and reloaded logits match: {logits_match}")
if not logits_match:
    raise AssertionError("Reloaded model logits differ from the original")

torch.save({
    "model_config": model_config,
    "model_state": regularized["latest_model_state"],
    "optimizer_state": regularized["latest_optimizer_state"],
    "completed_epochs": regularized["completed_epochs"],
    "loss_history": regularized["loss_history"],
    "train_acc_history": regularized["train_acc_history"],
    "val_loss_history": regularized["val_loss_history"],
    "val_acc_history": regularized["val_acc_history"],
}, models_dir / "checkpoint.pth")

summary = pd.DataFrame(summary_rows)
print(summary.to_string(index=False))

# Plot each run through its last completed epoch.

fig, (loss_ax, acc_ax) = plt.subplots(1, 2, figsize=(13, 5), layout="constrained")
for index, (name, experiment) in enumerate(experiments.items()):
    result = experiment["result"]
    epochs = range(1, result["completed_epochs"] + 1)
    color = f"C{index}"
    loss_ax.plot(epochs, result["loss_history"], color=color, label=f"{name} training")
    loss_ax.plot(epochs, result["val_loss_history"], "--", color=color, label=f"{name} validation")
    acc_ax.plot(epochs, result["train_acc_history"], color=color, label=f"{name} training")
    acc_ax.plot(epochs, result["val_acc_history"], "--", color=color, label=f"{name} validation")

loss_ax.set(title="Training and validation loss", xlabel="Epoch", ylabel="Cross-entropy loss")
acc_ax.set(title="Training and validation accuracy", xlabel="Epoch", ylabel="Accuracy")
for ax in (loss_ax, acc_ax):
    ax.xaxis.set_major_locator(plt.MaxNLocator(integer=True))
    ax.legend()
plt.show()
