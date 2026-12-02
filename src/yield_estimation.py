
def estimate_yield(fruit_count, average_weight_grams):
    """
    Estimate total fruit yield in kilograms.
    """

    if fruit_count < 0:
        raise ValueError("Fruit count cannot be negative")

    if average_weight_grams <= 0:
        raise ValueError("Average fruit weight must be positive")

    total_weight_grams = fruit_count * average_weight_grams

    total_weight_kg = total_weight_grams / 1000

    return total_weight_kg


if __name__ == "__main__":

    fruit_count = 100
    average_weight_grams = 150

    estimated_yield = estimate_yield(
        fruit_count,
        average_weight_grams
    )

    print("Total fruits:", fruit_count)
    print("Average fruit weight:", average_weight_grams, "grams")
    print("Estimated yield:", estimated_yield, "kg")
