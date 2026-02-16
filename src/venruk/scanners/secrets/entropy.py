import math
from collections import Counter


def calculate_shannon_entropy(data: str) -> float:
    """
    Calculates the Shannon entropy of a string.
    Higher entropy means the string is more random.
    """
    if not data:
        return 0.0

    entropy = 0.0
    length = len(data)
    occurrences = Counter(data)

    for count in occurrences.values():
        probability = count / length
        entropy -= probability * math.log2(probability)

    return entropy


def is_high_entropy(data: str, min_length: int = 16, threshold: float = 4.5) -> bool:
    """
    Checks if a string is likely to be a random secret (base64, hex, etc.)
    based on its Shannon entropy.
    """
    if len(data) < min_length:
        return False
    return calculate_shannon_entropy(data) >= threshold
