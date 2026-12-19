from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

QUANT_SCORE = Decimal("0.0001")
QUANT_TIE = Decimal("0.000001")
QUANT_PERCENT = Decimal("0.01")

def parse_decimal(raw_value):
    if raw_value is None:
        raise ValueError("Пустое значение")
    text = str(raw_value).strip().replace(",", ".")
    if not text:
        raise ValueError("Пустое значение")
    try:
        return Decimal(text)
    except InvalidOperation:
        raise ValueError(f"Некорректное число: {raw_value}")

def parse_money_to_kopecks(raw_value):
    amount = parse_decimal(raw_value)
    if amount < 0:
        raise ValueError("Сумма не может быть отрицательной")
    kopecks = (amount * Decimal("100")).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    return int(kopecks)

def format_kopecks(kopecks):
    rub = Decimal(kopecks) / Decimal("100")
    return f"{rub.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP):.2f}"

def calculate_ranking(products, criteria, values_map, budget_kopecks=None):
    if not products:
        return {"status": "empty_products", "message": "В наборе пока нет товаров.", "results": []}
    if not criteria:
        return {"status": "invalid_criteria", "message": "Добавьте хотя бы 2 критерия.", "results": []}

    if budget_kopecks is not None:
        eligible = [p for p in products if p["price_kopecks"] <= budget_kopecks]
        excluded = [p for p in products if p["price_kopecks"] > budget_kopecks]
    else:
        eligible = list(products)
        excluded = []

    if not eligible:
        return {"status": "no_budget_match", "message": "Ни один товар не проходит заданный бюджет.", "results": [], "excluded": excluded}

    raw_weights = {}
    total_weight = Decimal("0")
    for c in criteria:
        try:
            w = parse_decimal(c["weight"])
        except ValueError:
            return {"status": "invalid_weights", "message": f"Некорректный вес у критерия «{c['name']}».", "results": [], "excluded": excluded}
        if w < 0:
            return {"status": "invalid_weights", "message": f"Вес критерия «{c['name']}» не может быть отрицательным.", "results": [], "excluded": excluded}
        raw_weights[c["id"]] = w
        total_weight += w

    if total_weight <= 0:
        return {"status": "invalid_weights", "message": "Хотя бы один критерий должен иметь положительный вес.", "results": [], "excluded": excluded}

    norm_weights = {cid: w / total_weight for cid, w in raw_weights.items()}

    matrix = {}
    missing = []
    for p in eligible:
        matrix[p["id"]] = {}
        for c in criteria:
            if c.get("is_price"):
                val = Decimal(p["price_kopecks"]) / Decimal("100")
            else:
                raw_val = values_map.get((p["id"], c["id"]))
                if raw_val is None or str(raw_val).strip() == "":
                    missing.append((p["name"], c["name"]))
                    continue
                try:
                    val = parse_decimal(raw_val)
                except ValueError:
                    missing.append((p["name"], f"{c['name']} (ошибка числа)"))
                    continue
            matrix[p["id"]][c["id"]] = val

    if missing:
        return {"status": "incomplete_matrix", "message": "Матрица характеристик заполнена не полностью.", "missing": missing, "results": [], "excluded": excluded}

    min_vals = {c["id"]: min(matrix[p["id"]][c["id"]] for p in eligible) for c in criteria}
    max_vals = {c["id"]: max(matrix[p["id"]][c["id"]] for p in eligible) for c in criteria}

    results = []
    for p in eligible:
        total_score = Decimal("0")
        breakdown = []
        for c in criteria:
            cid = c["id"]
            x, mn, mx = matrix[p["id"]][cid], min_vals[cid], max_vals[cid]
            diff = mx - mn
            if diff == 0:
                norm_val = Decimal("1")
            elif c["direction"] == "max":
                norm_val = (x - mn) / diff
            else:
                norm_val = (mx - x) / diff
            w_norm = norm_weights[cid]
            contribution = w_norm * norm_val
            total_score += contribution
            breakdown.append({
                "criterion_id": cid, "name": c["name"], "unit": c["unit"], "direction": c["direction"],
                "raw_value": x, "norm_value": norm_val, "norm_weight": w_norm,
                "weight_pct": (w_norm * Decimal("100")).quantize(QUANT_PERCENT, rounding=ROUND_HALF_UP),
                "contribution": contribution,
            })
        for item in breakdown:
            share = (item["contribution"] / total_score) * Decimal("100") if total_score > 0 else Decimal("0")
            item["contribution_pct"] = share.quantize(QUANT_PERCENT, rounding=ROUND_HALF_UP)
        results.append({
            "product": p, "total_score": total_score,
            "total_score_display": str(total_score.quantize(QUANT_SCORE, rounding=ROUND_HALF_UP)),
            "total_pct_display": str((total_score * Decimal("100")).quantize(QUANT_PERCENT, rounding=ROUND_HALF_UP)),
            "breakdown": breakdown, "rank": 1,
        })

    results.sort(key=lambda r: (-r["total_score"], r["product"]["price_kopecks"], r["product"]["name"]))
    prev_score_key, prev_rank = None, 0
    for idx, row in enumerate(results, start=1):
        score_key = row["total_score"].quantize(QUANT_TIE, rounding=ROUND_HALF_UP)
        if prev_score_key is not None and score_key == prev_score_key:
            row["rank"] = prev_rank
        else:
            row["rank"] = idx
            prev_rank = idx
            prev_score_key = score_key

    return {"status": "ok", "results": results, "excluded": excluded}
