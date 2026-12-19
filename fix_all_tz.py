import os

os.makedirs("templates", exist_ok=True)
os.makedirs("tests", exist_ok=True)

files = {
    "templates/index.html": """{% extends "base.html" %}
{% block content %}
<h1>Наборы сравнения</h1>

<section class="card">
  <h2>Создать новый набор</h2>
  <form method="post" action="{{ url_for('create_comparison') }}" style="display:flex; flex-wrap:wrap; gap:10px; align-items:flex-end;">
    <input type="hidden" name="csrf_token" value="{{ csrf_token() }}">
    <div>
      <label class="muted" style="display:block; margin-bottom:4px;">Название набора</label>
      <input type="text" name="name" placeholder="Например: Планшеты для учёбы" required style="min-width:240px;">
    </div>
    <div>
      <label class="muted" style="display:block; margin-bottom:4px;">Тип товара</label>
      <input type="text" name="product_type" placeholder="Планшет" required>
    </div>
    <button class="primary" type="submit">Создать набор</button>
  </form>
</section>

<section class="card">
  <h2>Существующие наборы</h2>
  {% if comparisons %}
  <table>
    <thead>
      <tr>
        <th>Название</th>
        <th>Тип</th>
        <th>Товаров</th>
        <th>Критериев</th>
        <th>Действия</th>
      </tr>
    </thead>
    <tbody>
      {% for c in comparisons %}
      <tr>
        <td><strong>{{ c.name }}</strong></td>
        <td class="muted">{{ c.product_type }}</td>
        <td>{{ c.product_count }}</td>
        <td>{{ c.criteria_count }}</td>
        <td class="actions">
          <a class="btn" href="{{ url_for('products_view', comp_id=c.id) }}">Товары</a>
          <a class="btn" href="{{ url_for('weights_view', comp_id=c.id) }}">Веса</a>
          <a class="btn primary" href="{{ url_for('rating_view', comp_id=c.id) }}">Рейтинг</a>
          <form method="post" action="{{ url_for('delete_comparison', comp_id=c.id) }}" onsubmit="return confirm('Удалить набор «{{ c.name }}»?');" style="display:inline;">
            <input type="hidden" name="csrf_token" value="{{ csrf_token() }}">
            <button type="submit" style="color:#b91c1c;">Удалить</button>
          </form>
        </td>
      </tr>
      {% endfor %}
    </tbody>
  </table>
  {% else %}
  <p class="muted">Наборов пока нет. Создайте первый набор выше.</p>
  {% endif %}
</section>
{% endblock %}
""",
    "templates/products.html": """{% extends "base.html" %}
{% block content %}
<h1>{{ comp.name }}</h1>
<p class="muted">Тип товара: <strong>{{ comp.product_type }}</strong> · Рекомендуется 2–10 товаров и 2–8 критериев.</p>

<section class="card">
  <h2>Добавить товар</h2>
  <form method="post" action="{{ url_for('add_product', comp_id=comp.id) }}" style="display:flex; flex-wrap:wrap; gap:10px; align-items:flex-end;">
    <input type="hidden" name="csrf_token" value="{{ csrf_token() }}">
    <div>
      <label class="muted" style="display:block; margin-bottom:4px;">Название</label>
      <input type="text" name="name" placeholder="Модель товара" required>
    </div>
    <div>
      <label class="muted" style="display:block; margin-bottom:4px;">Цена (руб.)</label>
      <input type="text" name="price" placeholder="19990" required style="width:130px;">
    </div>
    <div>
      <label class="muted" style="display:block; margin-bottom:4px;">Ссылка (необязательно)</label>
      <input type="text" name="url" placeholder="https://...">
    </div>
    <button class="primary" type="submit">Добавить</button>
  </form>
</section>

<section class="card">
  <h2>Матрица характеристик</h2>
  {% if products %}
  <form method="post" action="{{ url_for('save_values', comp_id=comp.id) }}">
    <input type="hidden" name="csrf_token" value="{{ csrf_token() }}">
    <div style="overflow-x:auto;">
      <table>
        <thead>
          <tr>
            <th>Товар</th>
            <th>Цена (руб.)</th>
            {% for c in criteria %}
              {% if not c.is_price %}
                <th>{{ c.name }} ({{ c.unit }}, {% if c.direction == 'max' %}↑ макс{% else %}↓ мин{% endif %})</th>
              {% endif %}
            {% endfor %}
            <th></th>
          </tr>
        </thead>
        <tbody>
          {% for p in products %}
          <tr>
            <td><strong>{{ p.name }}</strong></td>
            <td>{{ format_kopecks(p.price_kopecks) }}</td>
            {% for c in criteria %}
              {% if not c.is_price %}
                <td>
                  <input type="text" name="val_{{ p.id }}_{{ c.id }}" value="{{ values_map.get((p.id, c.id), '') }}" style="width:100px;">
                </td>
              {% endif %}
            {% endfor %}
            <td>
              <button form="del-prod-{{ p.id }}" type="submit" style="color:#b91c1c;" onclick="return confirm('Удалить товар «{{ p.name }}»?');">×</button>
            </td>
          </tr>
          {% endfor %}
        </tbody>
      </table>
    </div>
    <div style="margin-top:16px; display:flex; gap:10px;">
      <button class="primary" type="submit">Сохранить значения</button>
      <a class="btn" href="{{ url_for('weights_view', comp_id=comp.id) }}">Перейти к весам и бюджету →</a>
    </div>
  </form>
  {% for p in products %}
    <form id="del-prod-{{ p.id }}" method="post" action="{{ url_for('delete_product', comp_id=comp.id, prod_id=p.id) }}" style="display:none;">
      <input type="hidden" name="csrf_token" value="{{ csrf_token() }}">
    </form>
  {% endfor %}
  {% else %}
  <p class="muted">В этом наборе пока нет товаров.</p>
  {% endif %}
</section>
{% endblock %}
""",
    "templates/rating.html": """{% extends "base.html" %}
{% block content %}
<h1>Рейтинг: {{ comp.name }}</h1>
<p class="muted">
  Бюджет: <strong>{% if comp.budget_kopecks is not none %}{{ format_kopecks(comp.budget_kopecks) }} руб.{% else %}не задан{% endif %}</strong>
  · Расчёт выполняется методом min-max по заданным весам критериев.
</p>

{% if calc.status == 'ok' %}
  <section class="card">
    <div style="overflow-x:auto;">
      <table>
        <thead>
          <tr>
            <th style="width: 70px;">Место</th>
            <th>Товар</th>
            <th style="width: 140px;">Цена</th>
            <th style="width: 240px;">Итоговый балл</th>
            <th>Вклад критериев в итог</th>
          </tr>
        </thead>
        <tbody>
          {% for row in calc.results %}
          <tr>
            <td>
              <span class="rank-badge {% if row.rank == 1 %}rank-1{% elif row.rank == 2 %}rank-2{% elif row.rank == 3 %}rank-3{% endif %}">
                {{ row.rank }}
              </span>
            </td>
            <td><strong>{{ row.product.name }}</strong></td>
            <td>{{ format_kopecks(row.product.price_kopecks) }} руб.</td>
            <td>
              <div class="score-wrap">
                <div class="score-bar">
                  <div class="score-fill" style="width: {{ row.total_pct_display }}%;"></div>
                </div>
                <span class="score-text">{{ row.total_score_display }} ({{ row.total_pct_display }}%)</span>
              </div>
            </td>
            <td style="font-size:12px; color:#8297A8;">
              {% for b in row.breakdown %}
                <span style="display:inline-block; margin-right:8px;">
                  {{ b.name }}: <strong style="color:#405568;">{{ b.contribution_pct }}%</strong>
                </span>
              {% endfor %}
            </td>
          </tr>
          {% endfor %}
        </tbody>
      </table>
    </div>
    <p class="muted" style="margin:14px 0 0; font-size:12px;">
      Примечание: данный рейтинг не является объективной оценкой качества товара и отражает исключительно расчёт по введённым характеристикам и субъективно заданным весам критериев.
    </p>
  </section>
{% else %}
  <section class="card">
    <p>{{ calc.message }}</p>
    <a class="btn" href="{{ url_for('products_view', comp_id=comp.id) }}">Проверить товары и матрицу</a>
    <a class="btn" href="{{ url_for('weights_view', comp_id=comp.id) }}">Проверить веса и бюджет</a>
  </section>
{% endif %}

{% if calc.excluded %}
  <section class="card">
    <h3>Исключены по бюджету</h3>
    <ul class="excluded-list">
      {% for p in calc.excluded %}
        <li>{{ p.name }} — {{ format_kopecks(p.price_kopecks) }} руб.</li>
      {% endfor %}
    </ul>
  </section>
{% endif %}
{% endblock %}
""",
    "tests/test_calculator.py": """from decimal import Decimal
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
""",
}

for path, content in files.items():
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)

print("Готово! Шаблоны и автотесты обновлены строго по ТЗ.")