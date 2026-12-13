"""Products sold at example.com. Every name and price is made up."""
from decimal import Decimal

PRODUCTS = {
    "MUG-01": {"name": "Stack mug", "price": Decimal("12.00")},
    "TEE-02": {"name": "Example tee", "price": Decimal("18.50")},
    "PIN-03": {"name": "Enamel pin", "price": Decimal("4.00")},
    "CAP-04": {"name": "Cap", "price": Decimal("15.00")},
}


def price_of(sku: str) -> Decimal:
    """Unit price of a product, or KeyError for an unknown SKU."""
    try:
        return PRODUCTS[sku]["price"]
    except KeyError:
        raise KeyError(f"unknown product: {sku}") from None
