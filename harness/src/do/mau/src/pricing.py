def discount(amount: int, percent: int) -> int:
    """Amount left after a discount, in cents."""
    return amount - amount * percent // 100


def shipping(amount: int) -> int:
    return 0 if amount >= 5000 else 500
