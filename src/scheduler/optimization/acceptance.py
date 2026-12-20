from math import exp, isfinite
from random import Random


def acceptance_probability(delta: float, temperature: float) -> float:
    if not isfinite(delta):
        raise ValueError("Objective delta must be finite.")
    if not isfinite(temperature) or temperature <= 0:
        raise ValueError("Temperature must be finite and greater than zero.")
    if delta <= 0:
        return 1.0
    return exp(-delta / temperature)


def accept_delta(
    delta: float,
    temperature: float,
    rng: Random,
) -> bool:
    probability = acceptance_probability(delta, temperature)
    if delta <= 0:
        return True
    return rng.random() < probability


metropolis_probability = acceptance_probability
should_accept = accept_delta
