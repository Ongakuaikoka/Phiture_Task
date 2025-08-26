from __future__ import annotations
from typing import List, Dict, Any, Tuple
import itertools
import math

PRICE_FLOOR = 20.0      # avoid freebies in every team
ALPHA = 0.85            # softness of price penalty in rating / price^ALPHA
RATING_WEIGHT = 1.5     # weight for absolute rating term
RATIO_WEIGHT  = 0.8     # weight for value-for-money term
PRICE_EPS = 1e-6        # to avoid division by zero

# Budget utilization bonus (spend MORE)
UTIL_BONUS = 10.0       # strength of the bonus
UTIL_BETA  = 1.25       # curvature (>1 = diminishing returns near full spend)

# top items per category
TOP_K= 3  # consider only top X by value from the category


def value_score(p: Dict[str, Any]) -> float:
    price_eff = max(float(p["price"]), PRICE_FLOOR)
    rating = float(p["rating"])
    return RATING_WEIGHT * rating + RATIO_WEIGHT * (rating / (price_eff ** ALPHA))


def _group_by_category(products: List[Dict[str, Any]]) -> Dict[str, List[Dict[str, Any]]]:
    by_cat: Dict[str, List[Dict[str, Any]]] = {}
    for p in products:
        by_cat.setdefault(p["category"], []).append(p)
    return by_cat


def _total_price(items: List[Dict[str, Any]]) -> float:
    return float(sum(float(p["price"]) for p in items))


def _try_value_optimized_team(products: List[Dict[str, Any]], budget: float) -> List[Dict[str, Any]] | None:
    """
    Exact search over combinations of 5 categories with pruning to top-K candidates
    per category (by value_score). Objective = sum(value_score) + utilization bonus.
    """
    by_cat = _group_by_category(products)
    if len(by_cat) < 5:
        return None
    for arr in by_cat.values():
        arr.sort(key=value_score, reverse=True)

    categories = list(by_cat.keys())
    best_team: List[Dict[str, Any]] | None = None
    best_score = -math.inf

    for cats in itertools.combinations(categories, 5):
        lists = [by_cat[c][:TOP_K] for c in cats]

        min_possible = sum(min(p["price"] for p in lst) for lst in lists)
        if min_possible > budget:
            continue

        for combo in itertools.product(*lists):
            total = _total_price(list(combo))
            if total <= budget:
                items_score = sum(value_score(p) for p in combo)
                util = min(total / budget, 1.0)
                score = items_score + UTIL_BONUS * (util ** UTIL_BETA)
                if score > best_score:
                    best_score = score
                    best_team = list(combo)

    if best_team is None:
        return None

    best_team.sort(key=lambda x: x["category"])
    return best_team


def _cheapest_item(items: List[Dict[str, Any]]) -> Dict[str, Any]:
    return min(items, key=lambda p: float(p["price"]))


def _min_spend_team(products: List[Dict[str, Any]], budget: float) -> List[Dict[str, Any]] | None:
    """
    Ignore value scoring and TOP_K pruning. For each 5-category set, take the *cheapest*
    item in that category. Pick the overall cheapest 5-category team that fits budget.
    """
    by_cat = _group_by_category(products)
    if len(by_cat) < 5:
        return None

    categories = list(by_cat.keys())
    best: Tuple[float, List[Dict[str, Any]]] | None = None

    for cats in itertools.combinations(categories, 5):
        cheapest_per_cat = [_cheapest_item(by_cat[c]) for c in cats]
        total = _total_price(cheapest_per_cat)
        if total <= budget:
            if best is None or total < best[0]:
                best = (total, cheapest_per_cat)

    if best is None:
        return None

    team = best[1]
    team.sort(key=lambda x: x["category"])
    return team

def _upgrade_team_cheap(team: List[Dict[str, Any]], products: List[Dict[str, Any]], budget: float) -> List[Dict[str, Any]]:
    """
    Given an initial feasible team and remaining budget, repeatedly upgrade items
    within to alternatives that increase value_score per extra $,
    as long as upgrades fit the remaining budget.
    """
    by_cat = _group_by_category(products)

    for arr in by_cat.values():
        arr.sort(key=value_score, reverse=True)

    current_by_cat = {p["category"]: dict(p) for p in team}
    spent = _total_price(team)

    def team_value(mapping: Dict[str, Dict[str, Any]]) -> float:
        return sum(value_score(p) for p in mapping.values())

    def try_within_category_upgrades(mapping: Dict[str, Dict[str, Any]], spent_now: float) -> Tuple[Dict[str, Dict[str, Any]], float]:
        remaining = budget - spent_now
        while True:
            best_gain_per_dollar = 0.0
            best_choice: Tuple[str, Dict[str, Any]] | None = None
            for cat, candidates in by_cat.items():
                if cat not in mapping:
                    continue
                current = mapping[cat]
                cur_score = value_score(current)
                cur_price = float(current["price"])
                for cand in candidates:
                    if cand is current:
                        continue
                    delta_price = float(cand["price"]) - cur_price
                    gain = value_score(cand) - cur_score
                    if delta_price <= 0:
                        if gain > 1e-9:
                            mapping[cat] = dict(cand)
                            spent_now += max(delta_price, 0.0)
                            remaining -= max(delta_price, 0.0)
                            break
                        continue
                    if delta_price <= remaining and gain > 1e-9:
                        eff = gain / delta_price
                        if eff > best_gain_per_dollar:
                            best_gain_per_dollar = eff
                            best_choice = (cat, cand)
                else:
                    pass
                if mapping.get(cat) is not current:
                    break
            if best_choice:
                cat, cand = best_choice
                cur = mapping[cat]
                delta_price = float(cand["price"]) - float(cur["price"])
                mapping[cat] = dict(cand)
                spent_now += delta_price
                remaining -= delta_price
                continue
            break
        return mapping, spent_now

    # within-category first
    current_by_cat, spent = try_within_category_upgrades(current_by_cat, spent)

    # category-swap local search
    improved = True
    while improved:
        improved = False
        base_value = team_value(current_by_cat)

        best_delta_value = 0.0
        best_move: Tuple[str, str, Dict[str, Any]] | None = None

        current_cats = set(current_by_cat.keys())
        other_cats = [c for c in by_cat.keys() if c not in current_cats]

        for drop_cat in list(current_cats):
            drop_item = current_by_cat[drop_cat]
            spent_without = spent - float(drop_item["price"])
            remaining_if_drop = budget - spent_without

            for add_cat in other_cats:
                for cand in by_cat[add_cat][:TOP_K]:
                    price_new = float(cand["price"])
                    if price_new > remaining_if_drop:
                        continue
                    delta_val = value_score(cand) - value_score(drop_item)
                    if delta_val > 1e-9 and delta_val > best_delta_value:
                        best_delta_value = delta_val
                        best_move = (drop_cat, add_cat, cand)

        if best_move:
            drop_cat, add_cat, cand = best_move
            spent = spent - float(current_by_cat[drop_cat]["price"]) + float(cand["price"])
            del current_by_cat[drop_cat]
            current_by_cat[add_cat] = dict(cand)
            improved = True

            current_by_cat, spent = try_within_category_upgrades(current_by_cat, spent)

    upgraded = [current_by_cat[c] for c in sorted(current_by_cat.keys())]
    return upgraded



def select_team(products: List[Dict[str, Any]], budget: float) -> List[Dict[str, Any]]:
    """
    1) Try value-optimized search (top-K per category) with utilization bonus.
    2) If no team fits, build the minimum-spend team (full dataset, cheapest per category).
    3) If that exists, greedily upgrade items to use remaining budget for best value gains.
    """
    if budget <= 0:
        raise ValueError("Budget must be positive.")

    by_cat = {}
    for p in products:
        by_cat.setdefault(p["category"], []).append(p)
    if len(by_cat) < 5:
        raise ValueError("Not enough distinct categories to build a team of 5.")

    # 1) Main value-optimized search (with utilization bonus)
    team = _try_value_optimized_team(products, budget)
    if team is not None:
        return sorted(team, key=lambda x: x["category"])

    # 2) Fallback: minimum-spend team
    min_team = _min_spend_team(products, budget)
    if min_team is None:
        raise ValueError("Could not build a valid team within budget.")

    # 3) Upgrade pass
    upgraded = _upgrade_team_cheap(min_team, products, budget)
    upgraded.sort(key=lambda x: x["category"])
    return upgraded
