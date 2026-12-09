import torch
import torch.nn as nn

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
# Validation dataset
torch.manual_seed(100)

x_val = (torch.rand(1000, 2) * 6) - 3
y_val = generate_labels(x_val)

#  Initialize model and import parameters from model.pth

imported_model = ModularClassifier(2, [128,128,128], 3, 0.1)

state_dict = torch.load("./model.pth",
                        map_location=torch.device('cpu'),
                        weights_only=True
                        )
imported_model.load_state_dict(state_dict)

imported_model_evaluated = evaluate_model(imported_model, x_val, y_val)

for key, value in imported_model_evaluated.items():
    print(f"{key}: {value}")



