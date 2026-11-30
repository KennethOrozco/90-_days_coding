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
    loss_history = []
    start = time.perf_counter()
    for epoch in range(epochs):
        running_loss = 0
        for batch_x, batch_y in loader:
            optimizer.zero_grad()
            logits = model(batch_x)
            loss = criterion(logits, batch_y)
            loss.backward()
            optimizer.step()
            running_loss += loss.item() * len(batch_x)
            optimizer_steps += 1
        epoch_loss = running_loss/len(loader.dataset)
        loss_history.append(epoch_loss)
    end = time.perf_counter()
    return {
        "loss_history": loss_history,
        "final_loss": epoch_loss,
        "optimizer_steps": optimizer_steps,
        "training_time": end - start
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

def report_summary(trained_model: dict , train_data: dict, test_data:dict) -> None:
    target_epochs = [10, 25, 50, 100]
    for epoch, loss in enumerate(trained_model["loss_history"], start=1):
        if epoch in target_epochs:
            print(F"Epoch {epoch} loss: {loss}")
    print(f"Optimizer steps: {trained_model["optimizer_steps"]}")
    print(f"Training time: {trained_model["training_time"]}")
    print(f"Final epoch loss: {trained_model["final_loss"]}")
    print(f"Training loss: {train_data["loss"]}")
    print(f"Training accuracy: {train_data["accuracy"]}")
    print(f"Testing loss: {test_data["loss"]}")
    print(f"Testing accuracy: {test_data["accuracy"]}")
    
torch.manual_seed(42)

x_train = (torch.rand(3000, 2) * 6) - 3

y_train = generate_labels(x_train)

train_dataset = TensorDataset(x_train, y_train)

train_loader_a = create_loader(train_dataset, 64)
train_loader_b = create_loader(train_dataset, 64)
train_loader_c = create_loader(train_dataset, 64)

torch.manual_seed(100)

x_test = (torch.rand(1000, 2) * 6) - 3

y_test = generate_labels(x_test)

learning_rate = 0.01
beta_1 = 0.9
beta_2 = 0.999
momentum = 0.9
epochs = 100


# Create optimizers for all three methods

torch.manual_seed(42)
model_a = MulticlassClassifier()

optimizer_a = torch.optim.SGD(
    model_a.parameters(),
    lr=learning_rate
)

torch.manual_seed(42)
model_b = MulticlassClassifier()

optimizer_b = torch.optim.SGD(
    model_b.parameters(),
    lr =learning_rate,
    momentum=momentum,
)

torch.manual_seed(42)
model_c = MulticlassClassifier()

optimizer_c = torch.optim.Adam(
    model_c.parameters(),
    learning_rate,
    betas =(beta_1, beta_2),
    eps=1e-8
)

# Train the three models

trained_a = train_model(model_a, train_loader_a, optimizer_a, epochs)
trained_b = train_model(model_b, train_loader_b, optimizer_b, epochs)
trained_c = train_model(model_c, train_loader_c, optimizer_c, epochs)

# Evaluate three models on train data 
train_data_a = evaluate_model(model_a, x_train, y_train)
train_data_b = evaluate_model(model_b, x_train, y_train)
train_data_c = evaluate_model(model_c, x_train, y_train)
# Evaluate the three models on test data
test_data_a = evaluate_model(model_a, x_test, y_test)
test_data_b = evaluate_model(model_b, x_test, y_test)
test_data_c = evaluate_model(model_c, x_test, y_test)

# Print report for all three models
print("SGD")
report_summary(trained_a, train_data_a, test_data_a)

print("Momentum")
report_summary(trained_b, train_data_b, test_data_b)

print("Adam")
report_summary(trained_c, train_data_c, test_data_c)

# Make a plot chart comparing the loss of the three models

loss_a = trained_a["loss_history"]
loss_b = trained_b["loss_history"]
loss_c = trained_c["loss_history"]

plt.plot(range(1,epochs + 1), loss_a, color="red", label="SGD")
plt.plot(range(1, epochs + 1), loss_b, color="blue", label="Momentum")
plt.plot(range(1, epochs + 1), loss_c, color="green", label="Adam")
plt.title("Average epoch loss comparison between models")
plt.xlabel("Epoch")
plt.ylabel("Average epoch loss")
plt.legend()
plt.show()


