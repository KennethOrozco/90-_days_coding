import torch
import torch.nn as nn
from torch.utils.data import TensorDataset, DataLoader
import time
import matplotlib.pyplot as plt

class MulticlassClassifier(nn.Module):
    def __init__(self):
        super().__init__()
        self.linear1 = nn.Linear(2, 32)
        self.relu = nn.ReLU()
        self.linear2 = nn.Linear(32,32)
        self.linear3 = nn.Linear(32, 3)

    def forward(self, x):
        x = self.linear1(x)
        x = self.relu(x)
        x = self.linear2(x)
        x = self.relu(x)
        return self.linear3(x)
    
def generate_labels(x: torch.Tensor) -> torch.Tensor: 
    distanced_square = x[:, 0] ** 2 + x[:, 1] ** 2
    mask_one = (distanced_square > 1) & (distanced_square <= 4)
    mask_two = distanced_square > 4
    y = torch.zeros_like(distanced_square, dtype=torch.long)
    y[mask_one] = 1
    y[mask_two] = 2
    return y

def train_model(
    model: nn.Module,
    loader: DataLoader,
    optimizer: torch.optim.Optimizer,
    epochs: int
) -> dict:
    model.train()
    criterion = nn.CrossEntropyLoss()
    optimizer_steps = 0
    completed_epochs = 0
    loss_history = []
    diverged = False
    start = time.perf_counter()
    for epoch in range(epochs):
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
    
    end = time.perf_counter()
    return {
            "loss_history": loss_history,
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

def report_summary(trained_model: dict , train_data: dict | None, test_data:dict | None) -> None:
    target_epochs = [10, 25, 50, 100]
    for epoch, loss in enumerate(trained_model["loss_history"], start=1):
        if epoch in target_epochs:
            print(F"Epoch {epoch} loss: {loss}")
    print(f"Optimizer steps: {trained_model["optimizer_steps"]}")
    print(f"Training time: {trained_model["training_time"]}")
    print(f"Final epoch loss: {trained_model["final_loss"]}")
    print(f"Diverged: {trained_model["diverged"]}")
    print(f"Completed Epochs: {trained_model["completed_epochs"]}")
    if train_data and test_data:
        print(f"Training loss: {train_data["loss"]}")
        print(f"Training accuracy: {train_data["accuracy"]}")
        print(f"Testing loss: {test_data["loss"]}")
        print(f"Testing accuracy: {test_data["accuracy"]}")



# Generate training labels, dataset, and loaders

torch.manual_seed(42)

x_train = (torch.rand(3000, 2) * 6) - 3

y_train = generate_labels(x_train)

train_dataset = TensorDataset(x_train, y_train)

# Generate testing labels

torch.manual_seed(100)

x_test = (torch.rand(1000, 2) * 6) - 3

y_test = generate_labels(x_test)

# Train and evaluate 5 models on different learning rate values

learning_rates = [0.0001, 0.001, 0.01, 0.1, 1.0]

epochs = 100

results = {}

for learning_rate in learning_rates:
    torch.manual_seed(42)

    model = MulticlassClassifier()
    optimizer = torch.optim.SGD(
        model.parameters(),
        lr=learning_rate
    )
    train_loader = create_loader(train_dataset, 64)
    training_results = train_model(model, train_loader, optimizer, epochs)
    diverged = training_results["diverged"]
    train_evaluation = evaluate_model(model, x_train, y_train) if not diverged else None
    test_evaluation = evaluate_model(model, x_test, y_test) if not diverged else None
    results[learning_rate] = {
        "training_results": training_results,
        "train_evaluation": train_evaluation,
        "test_evaluation": test_evaluation
    }
# Print the report summary and create a plot chart.
for lr in results:
    training_results = results[lr]["training_results"]
    print(f"Learning rate at {lr}")   
    report_summary(training_results, results[lr]["train_evaluation"], results[lr]["test_evaluation"])
    plt.plot(range(1, len(training_results["loss_history"] ) + 1), training_results["loss_history"], label=f"learning rate at {lr}")

plt.title("Loss comparison using different learning rates")
plt.xlabel("Epochs")
plt.ylabel("Average epoch loss")
plt.legend()
plt.show()


