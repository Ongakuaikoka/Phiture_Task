import json
from pathlib import Path
from pydantic import ValidationError
from typing import List, Dict, Any

from .models import Product


DATA_PATH = Path(__file__).parent / "products.json"

def load_products() -> List[Dict[str, Any]]:
    with open(DATA_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def load_products_validated(strict: bool = True):
    raw = load_products()
    products = []
    errors = []
    for i, item in enumerate(raw):
        try:
            products.append(Product(**item))
        except ValidationError as e:
            errors.append({"index": i, "errors": e.errors(), "item": item})
    if errors and strict:
        raise ValueError(f"Invalid dataset: {len(errors)} invalid rows")
    return products