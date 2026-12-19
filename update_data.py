# ... existing code ...
NEW_SETS = [
    {
        "name": "Смартфоны",
        "product_type": "Смартфон",
        "criteria": [
            {"name": "Цена", "unit": "руб.", "direction": "min", "weight": "3", "is_price": 1},
            {"name": "Объём памяти", "unit": "ГБ", "direction": "max", "weight": "2", "is_price": 0},
            {"name": "Ёмкость аккумулятора", "unit": "мА·ч", "direction": "max", "weight": "2", "is_price": 0},
            {"name": "Диагональ экрана", "unit": "дюймы", "direction": "max", "weight": "1", "is_price": 0},
        ],
        "products": [
            {"name": "Samsung Galaxy A55", "price_kopecks": 3899000, "vals": ["256", "5000", "6.6"]},
            {"name": "Xiaomi Redmi Note 13 Pro", "price_kopecks": 2999000, "vals": ["256", "5100", "6.67"]},
            {"name": "Apple iPhone 14", "price_kopecks": 6499000, "vals": ["128", "3279", "6.1"]},
            {"name": "Google Pixel 8a", "price_kopecks": 5299000, "vals": ["128", "4492", "6.1"]},
            {"name": "HONOR 200", "price_kopecks": 4199000, "vals": ["256", "5200", "6.7"]},
        ],
    },
    {
        "name": "Ноутбуки для учёбы и работы",
        "product_type": "Ноутбук",
        "criteria": [
            {"name": "Цена", "unit": "руб.", "direction": "min", "weight": "3", "is_price": 1},
            {"name": "Объём оперативной памяти", "unit": "ГБ", "direction": "max", "weight": "2", "is_price": 0},
            {"name": "Объём SSD", "unit": "ГБ", "direction": "max", "weight": "2", "is_price": 0},
            {"name": "Время автономной работы", "unit": "ч", "direction": "max", "weight": "1", "is_price": 0},
        ],
        "products": [
            {"name": "HONOR MagicBook X14", "price_kopecks": 5499000, "vals": ["16", "512", "11"]},
            {"name": "ASUS VivoBook 15", "price_kopecks": 4899000, "vals": ["8", "512", "8"]},
            {"name": "Lenovo IdeaPad Slim 5", "price_kopecks": 6299000, "vals": ["16", "1024", "13"]},
            {"name": "Huawei MateBook D 14", "price_kopecks": 5999000, "vals": ["16", "512", "12"]},
            {"name": "Acer Aspire 5", "price_kopecks": 4499000, "vals": ["8", "256", "7"]},
        ],
    },
]
# ... existing code ...
print("Готово! Загружены 2 набора (Ноутбуки и Смартфоны).")
# ... existing code ...