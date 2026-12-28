"""
Initialize the tests
"""

# Standard Library
import secrets


def random_id(n: int = 26) -> int:
    """
    Generate a random ID, used as EVE Id for testing purposes.

    :param n: Number of bits for the random ID
    :return: Randomly generated ID
    """

    return secrets.randbits(n)
