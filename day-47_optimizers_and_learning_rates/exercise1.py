# Get the updated weights using a SGD without momentum
def sgd(
    initial_weight: float,
    gradients: list[float],
    learning_rate: float
) -> list[float]:
    w = initial_weight
    weights = [w]
    for gradient in gradients:
        w -= learning_rate * gradient
        weights.append(w)
    return weights
        
# Get the updated weights using a SGD optimizer with momentum
def sgd_momentum(
    initial_weight: float,
    gradients: list[float],
    learning_rate: float,
    momentum: float
) -> list[float]:
    v = 0
    w = initial_weight
    weights = [w]
    for gradient in gradients:
        v = momentum * v + gradient
        w -= learning_rate * v
        weights.append(w)
    return weights

def print_history(results:list[float]) -> None:
    for index, result in enumerate(results):
        if index == 0:
            print(f"Initial Weight: {result}")
        else:
            print(f"Step {index} Updated Weight: {result}")

initial_weight = 4.0
gradients = [-3.0, -2.0, -4.0, 2.0, 1.0]
learning_rate = 0.1
momentum = 0.9

# Implement SGD with both functions on the data provided

sgd_at_nine = sgd(initial_weight, gradients, learning_rate)

sgd_with_momentum = sgd_momentum(initial_weight, gradients, learning_rate, momentum)

# Print the parameter histories

print("SGD Without Momentum")
print_history(sgd_at_nine)

print("SGD With Momentum")
print_history(sgd_with_momentum)

# Repeat the momentum experiment with coefficients 0.0, 0.5, 0.9, and 0.99

coefficients = [0.0, 0.5, 0.9, 0.99]

for coefficient in coefficients:
    print(f"SGD at Momentum {coefficient}")
    sgd_momentum_result = sgd_momentum(initial_weight, gradients, learning_rate, coefficient)
    print_history(sgd_momentum_result)