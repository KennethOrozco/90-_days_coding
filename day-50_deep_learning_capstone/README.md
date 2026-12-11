# Day 50 | Classifying handwritten digits with PyTorch

I trained two neural networks on MNIST to see how weight decay and early stopping affected performance on unseen digits. Both models flatten each 28 × 28 grayscale image into 784 inputs, pass them through two 128-unit ReLU layers, and produce a score for each digit from 0 to 9.

## How I chose the model

I selected the **regularized model**. After reviewing the experimental results, I established the following criterion for comparing the two runs. **When validation accuracies differed by 0.1 percentage points or less, I prioritized lower validation loss.** I made that decision after seeing the results, so the comparison is exploratory.

On the 10,000-image validation set, that margin corresponds to a difference of at most 10 correct predictions. Accuracy counts correct predictions, while cross-entropy also accounts for the probability assigned to the true digit. A confident mistake can therefore raise loss even when two models have nearly identical accuracy.

Within each run, the training code restores the weights from the epoch with the lowest validation loss and reports accuracy at that epoch. I applied the accuracy margin when comparing those restored models. The script saves the regularized model explicitly and does not automate that comparison.

## Experiment setup

I used seed 42 to split the MNIST training data into 50,000 training images and 10,000 validation images. The separate 10,000-image test set is used for final evaluation.

| Run | Weight decay | Early stopping |
| --- | ---: | --- |
| Baseline | 0 | Disabled |
| Regularized | 0.001 | Stop after 3 consecutive epochs without a decrease in validation loss |

Both runs use Adam with a learning rate of 0.001, batches of 128, cross-entropy loss, and a maximum of 20 epochs. Because I changed weight decay and early stopping together, this comparison cannot isolate the effect of either change.

## Run the project

From the `day-50_deep_learning_capstone` directory, run the following commands in a Python environment with compatible PyTorch and torchvision builds. The full [requirements file](requirements.txt) 

```bash
python -m pip install torch torchvision pandas matplotlib
python src/train.py
python src/predict.py
```

[Training](src/train.py) downloads MNIST into `data/`, checks gradients and parameter updates on one batch, then trains both models. It prints a comparison table and plots training and validation loss and accuracy. Close the plots to finish the script.

Training overwrites two files for the regularized run.

- `models/model.pth` contains the model configuration, best epoch, and weights with the lowest validation loss.
- `models/checkpoint.pth` contains the latest completed epoch's weights, optimizer state, configuration, and metric histories.

[Evaluation](src/predict.py) loads `models/model.pth`, prints test loss and accuracy, and displays ten images with predicted digits, confidence scores, and true labels.
