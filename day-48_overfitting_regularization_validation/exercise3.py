import torch
import torch.nn as nn
from torch.utils.data import TensorDataset, DataLoader
import matplotlib.pyplot as plt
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
    epochs: int
) -> dict:
    criterion = nn.CrossEntropyLoss()
    optimizer_steps = 0
    completed_epochs = 0
    loss_history = []
    val_loss_history = []
    val_acc_history = []
    diverged = False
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
            val_pred = torch.argmax(val_logits, dim=1)
            val_acc = (val_pred == y_val).float().mean().item()
            val_loss_history.append(val_loss.item())
            val_acc_history.append(val_acc)
    
    end = time.perf_counter()

    return {
            "loss_history": loss_history,
            "val_loss_history": val_loss_history,
            "val_accuracy_history": val_acc_history,
            "final_loss": loss_history[-1] if loss_history else float("nan"),
            "optimizer_steps": optimizer_steps,
            "training_time": end - start,
            "diverged": diverged,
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

def report_summary(training_results: dict , eval_noisy: dict | None, eval_clean:dict | None, parameter_count: int) -> None:
    if training_results["completed_epochs"] == 0:
        print("Training diverged before completing its first epoch!")
        return
    if training_results["diverged"]:
        print(f"Trianing diverged on epoch {training_results["completed_epochs"] + 1}")
    print(f"Trainable parameters: {parameter_count}")
    target_epochs = [10, 50, 100, 250, 500]
    for epoch, loss in enumerate(training_results["loss_history"], start=1):
        if epoch in target_epochs:
            print(F"Epoch {epoch} loss: {loss}")
    if eval_clean and eval_noisy:
        print(f"Final noisy training accuracy: {eval_noisy["accuracy"]}")
        print(f"Final clean training accuracy: {eval_clean["accuracy"]}")
    print(f"Final validation loss: {training_results["val_loss_history"][-1]}")
    print(f"Final validation accuracy: {training_results["val_accuracy_history"][-1]}")
    min_validation_loss = min(training_results["val_loss_history"])
    best_epoch = training_results["val_loss_history"].index(min_validation_loss) + 1
    print(f"Lowest validation loss: {min_validation_loss}")
    print(f"Epoch of lowest validation loss: {best_epoch}")
    print(f"Training time: {training_results["training_time"]}")
    

# Training dataset
torch.manual_seed(42)

x_train = (torch.rand(200, 2) * 6) - 3
y_train = generate_labels(x_train)
original_labels = y_train.clone()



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

dropout_values = [0.0, 0.1, 0.3, 0.5]


results = {}

for dropout in dropout_values:
    torch.manual_seed(42)
    model = ModularClassifier(2, [128, 128, 128], 3, dropout)
    parameter_count = sum(p.numel() for p in model.parameters()
                          if p.requires_grad)
    optimizer = torch.optim.Adam(
        model.parameters(),
        lr=0.001,
        eps=1e-8,
    )
    loader = create_loader(noisy_dataset, 32)
    training_results = train_model(model, loader, optimizer, x_val, y_val, 500)
    diverged = training_results["diverged"]
    noisy_train_evaluation = evaluate_model(model, x_train, y_train_noisy) if not diverged else None    # Evaluate noisy train data
    clean_train_evaluation = evaluate_model(model, x_train, y_train) if not diverged else None    # Evaluate the clean train data
    results[dropout] = {
        "training_results": training_results,
        "noisy_train_evaluation": noisy_train_evaluation,
        "clean_train_evaluation": clean_train_evaluation,
        "parameter_count": parameter_count
    }

#  Print report and plot training and validation graph.

for dropout, model_data in results.items():    
    training_results = model_data["training_results"]
    print(f"Model with dropout at {dropout}")
    report_summary(training_results, model_data["noisy_train_evaluation"], model_data["clean_train_evaluation"], model_data["parameter_count"])
    plt.plot(range(1, len(training_results["loss_history"]) + 1), training_results["loss_history"], label=f"dropout at {dropout}")

plt.title(f"Training loss history for dropout probabilities")
plt.xlabel("Epochs")
plt.ylabel("Training loss")
plt.legend()

plt.figure()

for dropout, model_data in results.items():
    training_results = model_data["training_results"]
    plt.plot(range(1, len(training_results["val_loss_history"]) + 1), training_results["val_loss_history"], label=f"dropout at {dropout}")
    
plt.title(f"Validation loss history for dropout probabilities")
plt.xlabel("Epochs")
plt.ylabel("Validation loss")
plt.legend()
plt.show()



torch.manual_seed(42)

x = torch.tensor([1.0, 2.0, 3.0, 4.0, 5.0, 6.0])

dropout = nn.Dropout(p=0.5)

dropout.train()

pass1 = dropout(x)
print("Forward pass 1: ", pass1)
pass2 = dropout(x)
print("Forward pass 2: ", pass2)
pass3 = dropout(x)
print("Forward pass 3: ", pass3)



dropout.eval()

eval_pass1 = dropout(x)
print("Forward pass 1: ", eval_pass1)
eval_pass2 = dropout(x)
print("Forward pass 2: ", eval_pass2)
eval_pass3 = dropout(x)
print("forward pass 3: ",eval_pass3)

