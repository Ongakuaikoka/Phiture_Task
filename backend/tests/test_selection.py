import json
from pathlib import Path
from app.selection import select_team, value_score

DATA_PATH = Path(__file__).parent.parent / "app" / "products.json"

def test_select_team_basic():
    products = json.loads(DATA_PATH.read_text("utf-8"))
    team = select_team(products, budget=500)
    assert len(team) == 5
    assert len({p["category"] for p in team}) == 5
    assert sum(p["price"] for p in team) <= 500

def test_value_score_monotonic_with_rating():
    p_low = {"price": 100, "rating": 4.0}
    p_high = {"price": 100, "rating": 4.5}
    assert value_score(p_high) > value_score(p_low)
