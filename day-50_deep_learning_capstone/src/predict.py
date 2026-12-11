from pathlib import Path
import matplotlib.pyplot as plt
import torch
from torch import nn
from torchvision import datasets, transforms

from utils import create_loader, evaluate_model, load_model


def main():
    project_dir = Path(__file__).resolve().parents[1]
    device = torch.device("cuda:0" if torch.cuda.is_available() else "cpu")
    model = load_model(project_dir / "models" / "model.pth", device)

    test_dataset = datasets.MNIST(
        root=project_dir / "data",
        train=False,
        download=True,
        transform=transforms.ToTensor(),
    )
    test_loader = create_loader(test_dataset, 128)

    # evaluate_model calls model.eval() and runs inference under torch.no_grad().
    metrics = evaluate_model(model, test_loader)
    print(f"Test loss: {metrics['loss']:.4f}")
    print(f"Test accuracy: {metrics['accuracy']:.2%}")

    images, labels = next(iter(test_loader))
    random_images = images[:10]
    random_labels = labels[:10]

    softmax = nn.Softmax(dim=1)
    model.eval()  # Set model to evaluation mode

    fig, axes = plt.subplots(2, 5, figsize=(12, 5))

    with torch.no_grad():  # Disable gradient tracking for faster inference
        for ax, img, label in zip(axes.flat, random_images, random_labels):
            # 1. Add batch dimension [1, C, H, W] and match model device (CPU/GPU)
            logit = model(img.unsqueeze(0).to(device))

            # 2. Get predicted class and highest confidence score
            probs = softmax(logit)
            confidence, prediction = torch.max(probs, dim=1)

            # 3. Plot image and combine all info in the title
            ax.imshow(img.squeeze(), cmap="gray")
            ax.set_title(
                f"Pred: {prediction.item()} ({confidence.item():.1%})\nTrue:"
                f" {label.item()}",
                fontsize=10,
            )
            ax.axis("off")

    plt.tight_layout()
    plt.show()


if __name__ == "__main__":
    main()
