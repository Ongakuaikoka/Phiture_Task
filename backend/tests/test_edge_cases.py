import math
from pydantic import ValidationError
from app.selection import value_score, select_team
from app.models import Product

def test_value_score_handles_zero_price():
    p = {"price": 0.0, "rating": 3.8}
    s = value_score(p)
    assert math.isfinite(s)
    assert s > 1.0

def test_premium_can_outscore_budget_when_rating_is_much_higher():
    premium = {"price": 300.0, "rating": 4.9}
    budget  = {"price": 60.0, "rating": 4.3}
    assert value_score(premium) > value_score(budget)

def test_expensive_low_rating_scores_poorly():
    bad = {"price": 999.0, "rating": 2.1}
    good = {"price": 110.0, "rating": 4.4}
    assert value_score(good) > value_score(bad)

def test_negative_price_rejected_by_pydantic():
    invalid = {"id": 999, "name": "Invalid", "category": "Accessories", "price": -5, "rating": 4.0}
    try:
        Product(**invalid)
        assert False, "Expected ValidationError for negative price"
    except ValidationError as e:
        assert "price" in str(e)

def test_rating_above_5_rejected_by_pydantic():
    invalid = {"id": 1000, "name": "Invalid", "category": "Electronics", "price": 50, "rating": 5.5}
    try:
        Product(**invalid)
        assert False, "Expected ValidationError for rating > 5"
    except ValidationError as e:
        assert "rating" in str(e)

def test_too_low_budget_raises():
    prods = [
        {"id": 1, "name": "A", "category": "C1", "price": 100, "rating": 4.0},
        {"id": 2, "name": "B", "category": "C2", "price": 100, "rating": 4.0},
        {"id": 3, "name": "C", "category": "C3", "price": 100, "rating": 4.0},
        {"id": 4, "name": "D", "category": "C4", "price": 100, "rating": 4.0},
        {"id": 5, "name": "E", "category": "C5", "price": 100, "rating": 4.0},
    ]
    try:
        select_team(prods, budget=10)
        assert False, "Expected ValueError for too-low budget"
    except ValueError as e:
        assert "within budget" in str(e) or "Budget must be positive" in str(e)

def test_not_enough_distinct_categories_raises():
    prods = [
        {"id": 1, "name": "A", "category": "C1", "price": 10, "rating": 4.0},
        {"id": 2, "name": "B", "category": "C2", "price": 10, "rating": 4.0},
        {"id": 3, "name": "C", "category": "C3", "price": 10, "rating": 4.0},
        {"id": 4, "name": "D", "category": "C4", "price": 10, "rating": 4.0},
    ]
    try:
        select_team(prods, budget=1000)
        assert False, "Expected ValueError for insufficient categories"
    except ValueError as e:
        assert "Not enough distinct categories" in str(e)

def test_duplicates_dont_break_selection_and_categories_remain_distinct():
    prods = [
        {"id": 7, "name": "Mechanical Keyboard", "category": "Electronics", "price": 70, "rating": 4.5},
        {"id": 7, "name": "Mechanical Keyboard", "category": "Electronics", "price": 65, "rating": 4.5},
        {"id": 2, "name": "Headphones", "category": "Audio", "price": 80, "rating": 4.6},
        {"id": 3, "name": "Desk", "category": "Furniture", "price": 120, "rating": 4.2},
        {"id": 4, "name": "Smartwatch", "category": "Wearables", "price": 100, "rating": 4.0},
        {"id": 5, "name": "Monitor", "category": "Displays", "price": 150, "rating": 4.4},
        {"id": 6, "name": "Dock", "category": "Accessories", "price": 40, "rating": 4.0},
    ]
    team = select_team(prods, budget=600)
    assert len(team) == 5
    assert len({p["category"] for p in team}) == 5
