import os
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
