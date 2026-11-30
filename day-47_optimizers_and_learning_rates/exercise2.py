import math
def adam(
    initial_weight: float,
    gradients: list[float],
    learning_rate: float,
    beta1: float = 0.9,
    beta2: float = 0.999,
    epsilon: float = 1e-8
) -> list[float]:
    mt = 0
    vt = 0
    w = initial_weight
    weights = [w]
    for step, gradient in enumerate(gradients, start=1):
        mt = beta1 * mt + (1 - beta1) * gradient    # First moment
        vt = beta2 * vt + (1 - beta2) * gradient ** 2    # Second moment
        mt_corrected = mt / (1 - beta1 ** step)    # Bias correction
        vt_corrected = vt / (1 - beta2 ** step)
        w = w - learning_rate * (mt_corrected /(math.sqrt(vt_corrected) + epsilon))    # Update current weight
        weights.append(w)
    return weights
    



initial_weight = 4.0
gradients = [-3.0, -2.0, -4.0, 2.0, 1.0]
learning_rate = 0.1

parameter_history = adam(initial_weight, gradients, learning_rate)

for step, parameter in enumerate(parameter_history):
    if step == 0:
        print("Initial Parameter: ", parameter)
    else:
        print(f"Step {step} Updated Parameter: {parameter}")