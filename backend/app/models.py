from pydantic import BaseModel, Field
from typing import List

class Product(BaseModel):
    id: int
    name: str
    category: str
    price: float = Field(ge=0)
    rating: float = Field(ge=0, le=5)

class TeamResponse(BaseModel):
    budget: float
    total_price: float
    products: List[Product]
