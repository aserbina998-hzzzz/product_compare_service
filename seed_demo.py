from db import get_connection, init_db, now_moscow_iso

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
