files = {
    "static/style.css": """* { box-sizing: border-box; }
body {
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
  margin: 0;
  background: #F1F4F6;
  color: #405568;
  line-height: 1.5;
}
.container {
  max-width: 1020px;
  margin: 0 auto;
  padding: 0 20px;
}
.topbar {
  background: #FFFFFF;
  border-bottom: 1px solid #D9E1E7;
  padding: 14px 0;
  margin-bottom: 28px;
  box-shadow: 0 1px 3px rgba(64, 85, 104, 0.05);
}
.topbar .container {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
}
.brand {
  color: #405568;
  text-decoration: none;
  font-weight: 700;
  font-size: 18px;
  letter-spacing: -0.02em;
}
.nav a {
  color: #8297A8;
  text-decoration: none;
  margin-left: 8px;
  font-size: 14px;
  font-weight: 500;
  padding: 6px 12px;
  border-radius: 8px;
  transition: background 0.15s, color 0.15s;
}
.nav a:hover {
  background: #F1F4F6;
  color: #405568;
}
h1 {
  font-size: 24px;
  font-weight: 700;
  color: #405568;
  margin: 0 0 18px;
  letter-spacing: -0.02em;
}
h2 {
  font-size: 17px;
  font-weight: 600;
  color: #405568;
  margin: 0 0 14px;
}
h3 {
  font-size: 15px;
  font-weight: 600;
  color: #405568;
  margin: 0 0 10px;
}
.card {
  background: #FFFFFF;
  border: 1px solid #D9E1E7;
  border-radius: 14px;
  padding: 22px;
  margin-bottom: 20px;
  box-shadow: 0 4px 12px rgba(64, 85, 104, 0.04);
}
table {
  width: 100%;
  border-collapse: separate;
  border-spacing: 0;
  font-size: 14px;
}
th, td {
  padding: 12px 14px;
  text-align: left;
  border-bottom: 1px solid #F1F4F6;
}
th {
  background: #F1F4F6;
  color: #405568;
  font-weight: 600;
  font-size: 13px;
  text-transform: uppercase;
  letter-spacing: 0.03em;
}
tr:last-child td {
  border-bottom: none;
}
tbody tr:hover td {
  background: #F8FAFB;
}
input[type="text"] {
  padding: 8px 12px;
  border: 1px solid #D9E1E7;
  border-radius: 8px;
  font-size: 14px;
  color: #405568;
  background: #FFFFFF;
  transition: border-color 0.15s, box-shadow 0.15s;
}
input[type="text"]:focus {
  outline: none;
  border-color: #8297A8;
  box-shadow: 0 0 0 3px rgba(130, 151, 168, 0.2);
}
button, .btn {
  display: inline-block;
  padding: 8px 14px;
  border: 1px solid #D9E1E7;
  border-radius: 8px;
  background: #FFFFFF;
  color: #405568;
  text-decoration: none;
  cursor: pointer;
  font-size: 13px;
  font-weight: 500;
  transition: all 0.15s;
}
button:hover, .btn:hover {
  background: #F1F4F6;
  border-color: #8297A8;
}
button.primary, .btn.primary {
  background: #405568 !important;
  color: #FFFFFF !important;
  border-color: #405568 !important;
}
button.primary:hover, .btn.primary:hover {
  background: #334555 !important;
  border-color: #334555 !important;
}
button.primary:hover, .btn.primary:hover {
  background: #334555;
  border-color: #334555;
}
.rank-badge {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 28px;
  height: 28px;
  border-radius: 50%;
  font-weight: 700;
  font-size: 13px;
  background: #F1F4F6;
  color: #8297A8;
}
.rank-1 { background: #405568; color: #FFFFFF; }
.rank-2 { background: #8297A8; color: #FFFFFF; }
.rank-3 { background: #D9E1E7; color: #405568; }
.score-wrap {
  display: flex;
  align-items: center;
  gap: 10px;
}
.score-bar {
  flex: 1;
  height: 8px;
  background: #D9E1E7;
  border-radius: 999px;
  overflow: hidden;
  min-width: 80px;
}
.score-fill {
  height: 100%;
  background: linear-gradient(90deg, #8297A8, #405568);
  border-radius: 999px;
}
.score-text {
  font-weight: 600;
  font-size: 13px;
  color: #405568;
  white-space: nowrap;
}
.muted {
  color: #8297A8;
  font-size: 14px;
  margin-bottom: 18px;
}
.excluded-list {
  margin: 0;
  padding-left: 18px;
  color: #8297A8;
}
.actions {
  white-space: nowrap;
  display: flex;
  gap: 6px;
}
""",
    "templates/rating.html": """{% extends "base.html" %}
{% block content %}
<h1>Рейтинг: {{ comp.name }}</h1>
<p class="muted">
  Бюджет: <strong>{% if comp.budget_kopecks is not none %}{{ format_kopecks(comp.budget_kopecks) }} руб.{% else %}не задан{% endif %}</strong>
  · Расчёт выполняется по вашим весам критериев
</p>
{% if calc.status == 'ok' %}
  <section class="card">
    <table>
      <thead>
        <tr>
          <th style="width: 70px;">Место</th>
          <th>Товар</th>
          <th style="width: 150px;">Цена</th>
          <th style="width: 260px;">Итоговый балл</th>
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
              <span class="score-text">{{ row.total_pct_display }}%</span>
            </div>
          </td>
        </tr>
        {% endfor %}
      </tbody>
    </table>
  </section>
{% else %}
  <section class="card">
    <p>{{ calc.message }}</p>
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
}

for path, content in files.items():
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)

print("Готово! Дизайн обновлён.")