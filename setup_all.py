import os

os.makedirs("templates", exist_ok=True)
os.makedirs("static", exist_ok=True)
os.makedirs("tests", exist_ok=True)

files = {
    "requirements.txt": "Flask==3.0.3\npytest==8.3.2\n",
    ".env.example": "SECRET_KEY=change-me-in-production\nDATABASE_PATH=data.db\n",
    "README.md": (
        "# Сервис сравнения товаров\n\n"
        "Запуск:\n"
        "pip install -r requirements.txt\n"
        "python seed_demo.py\n"
        "python app.py\n"
        "Открыть: http://127.0.0.1:5000\n"
    ),
    "db.py": '''import os
import sqlite3
from datetime import datetime
from zoneinfo import ZoneInfo

MOSCOW_TZ = ZoneInfo("Europe/Moscow")

def get_db_path():
    return os.environ.get("DATABASE_PATH", "data.db")

def get_connection(db_path=None):
    path = db_path or get_db_path()
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def now_moscow_iso():
    return datetime.now(MOSCOW_TZ).isoformat(timespec="seconds")

def init_db(db_path=None):
    conn = get_connection(db_path)
    try:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS comparisons (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                product_type TEXT NOT NULL,
                budget_kopecks INTEGER,
                is_demo INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS products (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                comparison_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                price_kopecks INTEGER NOT NULL CHECK (price_kopecks >= 0),
                url TEXT DEFAULT '',
                FOREIGN KEY (comparison_id) REFERENCES comparisons(id) ON DELETE CASCADE
            );
            CREATE TABLE IF NOT EXISTS criteria (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                comparison_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                unit TEXT NOT NULL,
                direction TEXT NOT NULL CHECK (direction IN ('min', 'max')),
                weight TEXT NOT NULL DEFAULT '1',
                is_price INTEGER NOT NULL DEFAULT 0,
                FOREIGN KEY (comparison_id) REFERENCES comparisons(id) ON DELETE CASCADE
            );
            CREATE TABLE IF NOT EXISTS product_values (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                product_id INTEGER NOT NULL,
                criterion_id INTEGER NOT NULL,
                value TEXT NOT NULL,
                UNIQUE (product_id, criterion_id),
                FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE CASCADE,
                FOREIGN KEY (criterion_id) REFERENCES criteria(id) ON DELETE CASCADE
            );
        """)
        conn.commit()
    finally:
        conn.close()
''',
    "calculator.py": '''from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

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
''',
    "seed_demo.py": '''from db import get_connection, init_db, now_moscow_iso

DEMO_SETS = [
    {
        "name": "Учебный набор: Ноутбуки для учёбы",
        "product_type": "Ноутбук",
        "criteria": [
            {"name": "Цена", "unit": "руб.", "direction": "min", "weight": "3", "is_price": 1},
            {"name": "ОЗУ", "unit": "ГБ", "direction": "max", "weight": "2", "is_price": 0},
            {"name": "Аккумулятор", "unit": "Вт·ч", "direction": "max", "weight": "2", "is_price": 0},
            {"name": "Вес", "unit": "кг", "direction": "min", "weight": "1", "is_price": 0},
        ],
        "products": [
            {"name": "Альфа 14", "price_kopecks": 5499000, "vals": ["16", "55", "1.4"]},
            {"name": "Бета 15", "price_kopecks": 4899000, "vals": ["8", "48", "1.7"]},
            {"name": "Гамма 14", "price_kopecks": 6299000, "vals": ["16", "65", "1.3"]},
            {"name": "Дельта 13", "price_kopecks": 5999000, "vals": ["16", "50", "1.2"]},
            {"name": "Эпсилон 15", "price_kopecks": 4499000, "vals": ["8", "42", "1.8"]},
        ],
    },
    {
        "name": "Учебный набор: Облачные хранилища",
        "product_type": "Облако",
        "criteria": [
            {"name": "Цена в месяц", "unit": "руб.", "direction": "min", "weight": "2", "is_price": 1},
            {"name": "Объём", "unit": "ГБ", "direction": "max", "weight": "3", "is_price": 0},
            {"name": "Скорость", "unit": "Мбит/с", "direction": "max", "weight": "1", "is_price": 0},
        ],
        "products": [
            {"name": "Облако Старт", "price_kopecks": 19900, "vals": ["100", "100"]},
            {"name": "Облако База", "price_kopecks": 29900, "vals": ["250", "150"]},
            {"name": "Облако Плюс", "price_kopecks": 49900, "vals": ["500", "200"]},
        ],
    },
]

def seed_demo_data(db_path=None):
    init_db(db_path)
    conn = get_connection(db_path)
    added = 0
    try:
        for demo in DEMO_SETS:
            if conn.execute("SELECT id FROM comparisons WHERE name = ? AND is_demo = 1", (demo["name"],)).fetchone():
                continue
            comp_id = conn.execute(
                "INSERT INTO comparisons (name, product_type, budget_kopecks, is_demo, created_at) VALUES (?, ?, NULL, 1, ?)",
                (demo["name"], demo["product_type"], now_moscow_iso()),
            ).lastrowid
            non_price_ids = []
            for c in demo["criteria"]:
                cid = conn.execute(
                    "INSERT INTO criteria (comparison_id, name, unit, direction, weight, is_price) VALUES (?, ?, ?, ?, ?, ?)",
                    (comp_id, c["name"], c["unit"], c["direction"], c["weight"], c["is_price"]),
                ).lastrowid
                if not c["is_price"]:
                    non_price_ids.append(cid)
            for p in demo["products"]:
                pid = conn.execute(
                    "INSERT INTO products (comparison_id, name, price_kopecks, url) VALUES (?, ?, ?, '')",
                    (comp_id, p["name"], p["price_kopecks"]),
                ).lastrowid
                for cid, val in zip(non_price_ids, p["vals"]):
                    conn.execute("INSERT INTO product_values (product_id, criterion_id, value) VALUES (?, ?, ?)", (pid, cid, val))
            added += 1
        conn.commit()
    finally:
        conn.close()
    return added

if __name__ == "__main__":
    print(f"Готово. Добавлено наборов: {seed_demo_data()}")
''',
    "app.py": '''import os
import secrets
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, flash, session, abort
from db import get_connection, init_db, now_moscow_iso
from calculator import calculate_ranking, parse_decimal, parse_money_to_kopecks, format_kopecks

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-local-secret")
init_db()

def get_csrf_token():
    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_hex(16)
    return session["csrf_token"]

@app.context_processor
def inject_helpers():
    return {"csrf_token": get_csrf_token, "format_kopecks": format_kopecks}

def verify_csrf(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if request.method == "POST":
            if request.form.get("csrf_token", "") != session.get("csrf_token", ""):
                abort(400)
        return f(*args, **kwargs)
    return wrapper

def fetch_bundle(conn, comp_id):
    comp = conn.execute("SELECT * FROM comparisons WHERE id = ?", (comp_id,)).fetchone()
    if not comp:
        return None, [], [], {}
    products = conn.execute("SELECT * FROM products WHERE comparison_id = ? ORDER BY id", (comp_id,)).fetchall()
    criteria = conn.execute("SELECT * FROM criteria WHERE comparison_id = ? ORDER BY id", (comp_id,)).fetchall()
    rows = conn.execute(
        "SELECT pv.product_id, pv.criterion_id, pv.value FROM product_values pv JOIN products p ON p.id = pv.product_id WHERE p.comparison_id = ?",
        (comp_id,),
    ).fetchall()
    return dict(comp), [dict(p) for p in products], [dict(c) for c in criteria], {(r["product_id"], r["criterion_id"]): r["value"] for r in rows}

@app.route("/")
def index():
    conn = get_connection()
    rows = conn.execute("""
        SELECT c.*,
               (SELECT COUNT(*) FROM products p WHERE p.comparison_id = c.id) AS product_count,
               (SELECT COUNT(*) FROM criteria cr WHERE cr.comparison_id = c.id) AS criteria_count
        FROM comparisons c ORDER BY c.id DESC
    """).fetchall()
    conn.close()
    return render_template("index.html", comparisons=[dict(r) for r in rows])

@app.route("/comparisons/create", methods=["POST"])
@verify_csrf
def create_comparison():
    name = request.form.get("name", "").strip()
    product_type = request.form.get("product_type", "").strip()
    if not name or not product_type:
        flash("Укажите название и тип товара.", "error")
        return redirect(url_for("index"))
    conn = get_connection()
    cid = conn.execute("INSERT INTO comparisons (name, product_type, budget_kopecks, is_demo, created_at) VALUES (?, ?, NULL, 0, ?)", (name, product_type, now_moscow_iso())).lastrowid
    conn.execute("INSERT INTO criteria (comparison_id, name, unit, direction, weight, is_price) VALUES (?, 'Цена', 'руб.', 'min', '1', 1)", (cid,))
    conn.execute("INSERT INTO criteria (comparison_id, name, unit, direction, weight, is_price) VALUES (?, 'Качество', 'балл', 'max', '1', 0)", (cid,))
    conn.commit()
    conn.close()
    return redirect(url_for("products_view", comp_id=cid))

@app.route("/comparisons/<int:comp_id>/delete", methods=["POST"])
@verify_csrf
def delete_comparison(comp_id):
    conn = get_connection()
    conn.execute("DELETE FROM comparisons WHERE id = ?", (comp_id,))
    conn.commit()
    conn.close()
    return redirect(url_for("index"))

@app.route("/comparisons/<int:comp_id>/products")
def products_view(comp_id):
    conn = get_connection()
    comp, products, criteria, values_map = fetch_bundle(conn, comp_id)
    conn.close()
    if not comp:
        abort(404)
    return render_template("products.html", comp=comp, products=products, criteria=criteria, values_map=values_map)

@app.route("/comparisons/<int:comp_id>/products/add", methods=["POST"])
@verify_csrf
def add_product(comp_id):
    name = request.form.get("name", "").strip()
    try:
        price_kopecks = parse_money_to_kopecks(request.form.get("price", ""))
    except ValueError as e:
        flash(str(e), "error")
        return redirect(url_for("products_view", comp_id=comp_id))
    conn = get_connection()
    conn.execute("INSERT INTO products (comparison_id, name, price_kopecks, url) VALUES (?, ?, ?, '')", (comp_id, name, price_kopecks))
    conn.commit()
    conn.close()
    return redirect(url_for("products_view", comp_id=comp_id))

@app.route("/comparisons/<int:comp_id>/products/<int:prod_id>/delete", methods=["POST"])
@verify_csrf
def delete_product(comp_id, prod_id):
    conn = get_connection()
    conn.execute("DELETE FROM products WHERE id = ? AND comparison_id = ?", (prod_id, comp_id))
    conn.commit()
    conn.close()
    return redirect(url_for("products_view", comp_id=comp_id))

@app.route("/comparisons/<int:comp_id>/values/save", methods=["POST"])
@verify_csrf
def save_values(comp_id):
    conn = get_connection()
    comp, products, criteria, _ = fetch_bundle(conn, comp_id)
    for p in products:
        for c in criteria:
            if c["is_price"]:
                continue
            raw = request.form.get(f"val_{p['id']}_{c['id']}", "").strip()
            if raw == "":
                conn.execute("DELETE FROM product_values WHERE product_id = ? AND criterion_id = ?", (p["id"], c["id"]))
            else:
                conn.execute("INSERT INTO product_values (product_id, criterion_id, value) VALUES (?, ?, ?) ON CONFLICT(product_id, criterion_id) DO UPDATE SET value = excluded.value", (p["id"], c["id"], raw.replace(",", ".")))
    conn.commit()
    conn.close()
    flash("Сохранено.", "success")
    return redirect(url_for("products_view", comp_id=comp_id))

@app.route("/comparisons/<int:comp_id>/weights")
def weights_view(comp_id):
    conn = get_connection()
    comp, products, criteria, _ = fetch_bundle(conn, comp_id)
    conn.close()
    if not comp:
        abort(404)
    return render_template("weights.html", comp=comp, products=products, criteria=criteria)

@app.route("/comparisons/<int:comp_id>/weights/save", methods=["POST"])
@verify_csrf
def save_weights_and_budget(comp_id):
    budget_raw = request.form.get("budget", "").strip()
    budget_kopecks = None if budget_raw == "" else parse_money_to_kopecks(budget_raw)
    conn = get_connection()
    comp, _, criteria, _ = fetch_bundle(conn, comp_id)
    conn.execute("UPDATE comparisons SET budget_kopecks = ? WHERE id = ?", (budget_kopecks, comp_id))
    for c in criteria:
        w = parse_decimal(request.form.get(f"weight_{c['id']}", "1"))
        conn.execute("UPDATE criteria SET weight = ? WHERE id = ?", (str(w), c["id"]))
    conn.commit()
    conn.close()
    return redirect(url_for("rating_view" if request.form.get("next") == "rating" else "weights_view", comp_id=comp_id))

@app.route("/comparisons/<int:comp_id>/rating")
def rating_view(comp_id):
    conn = get_connection()
    comp, products, criteria, values_map = fetch_bundle(conn, comp_id)
    conn.close()
    if not comp:
        abort(404)
    calc = calculate_ranking(products, criteria, values_map, comp["budget_kopecks"])
    return render_template("rating.html", comp=comp, products=products, criteria=criteria, calc=calc)

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
''',
    "static/style.css": "body{font-family:Arial,sans-serif;margin:0;background:#f5f6f8;color:#222}.container{max-width:1000px;margin:0 auto;padding:0 16px}.topbar{background:#1f2937;color:#fff;padding:12px 0;margin-bottom:20px}.topbar .container{display:flex;justify-content:space-between;align-items:center}.brand,.nav a{color:#fff;text-decoration:none;margin-right:14px}.card{background:#fff;border:1px solid #e5e7eb;border-radius:6px;padding:16px;margin-bottom:16px}table{width:100%;border-collapse:collapse}th,td{border:1px solid #e5e7eb;padding:8px;text-align:left}button,.btn{padding:6px 12px;border:1px solid #d1d5db;border-radius:4px;background:#fff;color:#111;text-decoration:none;cursor:pointer}.primary{background:#2563eb;color:#fff;border-color:#2563eb}.danger{color:#b91c1c}",
    "static/app.js": "",
    "templates/base.html": '''<!doctype html><html lang="ru"><head><meta charset="utf-8"><title>Сравнение товаров</title><link rel="stylesheet" href="{{ url_for('static', filename='style.css') }}"></head><body><header class="topbar"><div class="container"><a class="brand" href="{{ url_for('index') }}">Сравнение товаров</a>{% if comp is defined and comp %}<nav class="nav"><a href="{{ url_for('index') }}">Все наборы</a><a href="{{ url_for('products_view', comp_id=comp.id) }}">Товары</a><a href="{{ url_for('weights_view', comp_id=comp.id) }}">Веса и бюджет</a><a href="{{ url_for('rating_view', comp_id=comp.id) }}">Рейтинг</a></nav>{% endif %}</div></header><main class="container">{% block content %}{% endblock %}</main></body></html>''',
    "templates/index.html": '''{% extends "base.html" %}{% block content %}<h1>Наборы сравнения</h1><section class="card"><h2>Существующие наборы</h2><table><thead><tr><th>Название</th><th>Товаров</th><th>Критериев</th><th>Действия</th></tr></thead><tbody>{% for c in comparisons %}<tr><td>{{ c.name }}</td><td>{{ c.product_count }}</td><td>{{ c.criteria_count }}</td><td><a class="btn" href="{{ url_for('products_view', comp_id=c.id) }}">Товары</a> <a class="btn" href="{{ url_for('weights_view', comp_id=c.id) }}">Веса</a> <a class="btn primary" href="{{ url_for('rating_view', comp_id=c.id) }}">Рейтинг</a></td></tr>{% endfor %}</tbody></table></section>{% endblock %}''',
    "templates/products.html": '''{% extends "base.html" %}{% block content %}<h1>{{ comp.name }}</h1><section class="card"><form method="post" action="{{ url_for('save_values', comp_id=comp.id) }}"><input type="hidden" name="csrf_token" value="{{ csrf_token() }}"><table><thead><tr><th>Товар</th><th>Цена</th>{% for c in criteria %}{% if not c.is_price %}<th>{{ c.name }} ({{ c.unit }})</th>{% endif %}{% endfor %}</tr></thead><tbody>{% for p in products %}<tr><td>{{ p.name }}</td><td>{{ format_kopecks(p.price_kopecks) }}</td>{% for c in criteria %}{% if not c.is_price %}<td><input type="text" name="val_{{ p.id }}_{{ c.id }}" value="{{ values_map.get((p.id, c.id), '') }}"></td>{% endif %}{% endfor %}</tr>{% endfor %}</tbody></table><br><button class="primary" type="submit">Сохранить</button> <a class="btn" href="{{ url_for('weights_view', comp_id=comp.id) }}">Веса и бюджет →</a></form></section>{% endblock %}''',
    "templates/weights.html": '''{% extends "base.html" %}{% block content %}<h1>Веса и бюджет: {{ comp.name }}</h1><section class="card"><form method="post" action="{{ url_for('save_weights_and_budget', comp_id=comp.id) }}"><input type="hidden" name="csrf_token" value="{{ csrf_token() }}"><p>Бюджет (руб.): <input type="text" name="budget" value="{% if comp.budget_kopecks is not none %}{{ format_kopecks(comp.budget_kopecks) }}{% endif %}"></p><table><thead><tr><th>Критерий</th><th>Вес</th></tr></thead><tbody>{% for c in criteria %}<tr><td>{{ c.name }}</td><td><input type="text" name="weight_{{ c.id }}" value="{{ c.weight }}"></td></tr>{% endfor %}</tbody></table><br><button class="primary" type="submit" name="next" value="rating">Сохранить и построить рейтинг →</button></form></section>{% endblock %}''',
    "templates/rating.html": '''{% extends "base.html" %}{% block content %}<h1>Рейтинг: {{ comp.name }}</h1>{% if calc.status == 'ok' %}<section class="card"><table><thead><tr><th>Место</th><th>Товар</th><th>Цена</th><th>Балл</th></tr></thead><tbody>{% for row in calc.results %}<tr><td>{{ row.rank }}</td><td>{{ row.product.name }}</td><td>{{ format_kopecks(row.product.price_kopecks) }}</td><td>{{ row.total_score_display }} ({{ row.total_pct_display }}%)</td></tr>{% endfor %}</tbody></table></section>{% else %}<section class="card"><p>{{ calc.message }}</p></section>{% endif %}{% if calc.excluded %}<section class="card"><h3>Исключены по бюджету</h3><ul>{% for p in calc.excluded %}<li>{{ p.name }} — {{ format_kopecks(p.price_kopecks) }} руб.</li>{% endfor %}</ul></section>{% endif %}{% endblock %}''',
}

for path, content in files.items():
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)

print("Готово! Все файлы созданы.")
