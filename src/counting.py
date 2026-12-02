
def count_unique_fruits(track_ids):
    """
    Count unique fruit tracking IDs.
    """

    unique_ids = set(track_ids)

    return len(unique_ids)


if __name__ == "__main__":

    # Example tracking IDs from multiple frames
    track_ids = [1, 2, 3, 1, 2, 4, 3, 5, 4]

    total = count_unique_fruits(track_ids)

    print("Unique fruits counted:", total)
