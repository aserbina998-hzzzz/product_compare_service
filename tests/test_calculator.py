from decimal import Decimal
from calculator import calculate_ranking

def test_acceptance_equal_scores():
    # A: цена 100, качество 8; B: цена 200, качество 10; равные веса дают 0,5 обоим.
    products = [
        {"id": 1, "name": "A", "price_kopecks": 10000},
        {"id": 2, "name": "B", "price_kopecks": 20000},
    ]
    criteria = [
        {"id": 1, "name": "Цена", "unit": "руб.", "direction": "min", "weight": "1", "is_price": 1},
        {"id": 2, "name": "Качество", "unit": "балл", "direction": "max", "weight": "1", "is_price": 0},
    ]
    values = {(1, 2): "8", (2, 2): "10"}
    res = calculate_ranking(products, criteria, values)
    assert res["status"] == "ok"
    assert res["results"][0]["total_score"] == Decimal("0.5")
    assert res["results"][1]["total_score"] == Decimal("0.5")
    assert res["results"][0]["rank"] == 1
    assert res["results"][1]["rank"] == 1

def test_acceptance_budget_filter():
    # Бюджет 150 оставляет только A.
    products = [
        {"id": 1, "name": "A", "price_kopecks": 10000},
        {"id": 2, "name": "B", "price_kopecks": 20000},
    ]
    criteria = [
        {"id": 1, "name": "Цена", "unit": "руб.", "direction": "min", "weight": "1", "is_price": 1},
        {"id": 2, "name": "Качество", "unit": "балл", "direction": "max", "weight": "1", "is_price": 0},
    ]
    values = {(1, 2): "8", (2, 2): "10"}
    res = calculate_ranking(products, criteria, values, budget_kopecks=15000)
    assert res["status"] == "ok"
    assert len(res["results"]) == 1
    assert res["results"][0]["product"]["name"] == "A"
    assert len(res["excluded"]) == 1

def test_zero_weights_blocked():
    products = [{"id": 1, "name": "A", "price_kopecks": 10000}]
    criteria = [{"id": 1, "name": "Цена", "unit": "руб.", "direction": "min", "weight": "0", "is_price": 1}]
    res = calculate_ranking(products, criteria, {})
    assert res["status"] == "invalid_weights"

def test_equal_values_no_zero_division():
    products = [
        {"id": 1, "name": "A", "price_kopecks": 10000},
        {"id": 2, "name": "B", "price_kopecks": 10000},
    ]
    criteria = [
        {"id": 1, "name": "Цена", "unit": "руб.", "direction": "min", "weight": "1", "is_price": 1},
        {"id": 2, "name": "Качество", "unit": "балл", "direction": "max", "weight": "1", "is_price": 0},
    ]
    values = {(1, 2): "10", (2, 2): "10"}
    res = calculate_ranking(products, criteria, values)
    assert res["status"] == "ok"
    assert res["results"][0]["total_score"] == Decimal("1")
    assert res["results"][1]["total_score"] == Decimal("1")
