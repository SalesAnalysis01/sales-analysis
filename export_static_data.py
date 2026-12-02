import os
import json
from sqlalchemy import text
from python_analysis.db_connection import get_engine

engine = get_engine()
os.makedirs("static/data", exist_ok=True)

def fetch_for_state(conn, state):
    state_filter = "" if state == "ALL" else "AND c.customer_state = :state"
    params = {} if state == "ALL" else {"state": state}

    kpi_row = conn.execute(text(f"""
        SELECT COALESCE(SUM(p.payment_value), 0), COUNT(DISTINCT o.order_id)
        FROM orders o
        LEFT JOIN payments p ON o.order_id = p.order_id
        LEFT JOIN customers c ON o.customer_id = c.customer_id
        WHERE 1=1 {state_filter}
    """), params).fetchone()
    total_revenue = float(kpi_row[0] or 0)
    total_orders = int(kpi_row[1] or 0)
    aov = total_revenue / total_orders if total_orders > 0 else 0

    late_rate = float(conn.execute(text(f"""
        SELECT AVG(CASE WHEN o.order_delivered_customer_date > o.order_estimated_delivery_date THEN 1 ELSE 0 END) * 100
        FROM orders o
        LEFT JOIN customers c ON o.customer_id = c.customer_id
        WHERE o.order_status = 'delivered'
          AND o.order_delivered_customer_date IS NOT NULL
          AND o.order_estimated_delivery_date IS NOT NULL {state_filter}
    """), params).scalar() or 0)

    monthly_rows = conn.execute(text(f"""
        SELECT DATE_FORMAT(o.order_purchase_timestamp, '%Y-%m') AS ym, SUM(p.payment_value)
        FROM orders o
        LEFT JOIN payments p ON o.order_id = p.order_id
        LEFT JOIN customers c ON o.customer_id = c.customer_id
        WHERE o.order_purchase_timestamp IS NOT NULL {state_filter}
        GROUP BY ym ORDER BY ym
    """), params).fetchall()

    cat_rows = conn.execute(text(f"""
        SELECT COALESCE(tr.product_category_name_english, pr.product_category_name, 'Unknown') AS category, SUM(i.price) AS rev
        FROM order_items i
        JOIN orders o ON i.order_id = o.order_id
        JOIN customers c ON o.customer_id = c.customer_id
        JOIN products pr ON i.product_id = pr.product_id
        LEFT JOIN category_translation tr ON pr.product_category_name = tr.product_category_name
        WHERE 1=1 {state_filter}
        GROUP BY category ORDER BY rev DESC LIMIT 10
    """), params).fetchall()

    pay_rows = conn.execute(text(f"""
        SELECT p.payment_type, COUNT(*) AS cnt
        FROM payments p
        JOIN orders o ON p.order_id = o.order_id
        JOIN customers c ON o.customer_id = c.customer_id
        WHERE p.payment_type IS NOT NULL {state_filter}
        GROUP BY p.payment_type ORDER BY cnt DESC
    """), params).fetchall()

    return {
        "kpis": {
            "total_revenue": round(total_revenue, 2),
            "total_orders": total_orders,
            "aov": round(aov, 2),
            "late_rate": round(late_rate, 2),
        },
        "monthly": {
            "labels": [r[0] for r in monthly_rows if r[0]],
            "values": [round(float(r[1] or 0), 2) for r in monthly_rows if r[0]],
        },
        "categories": {
            "labels": [r[0] for r in cat_rows],
            "values": [round(float(r[1] or 0), 2) for r in cat_rows],
        },
        "payments": {
            "labels": [r[0] for r in pay_rows],
            "values": [int(r[1]) for r in pay_rows],
        },
    }

with engine.connect() as conn:
    states = [r[0] for r in conn.execute(text(
        "SELECT DISTINCT customer_state FROM customers WHERE customer_state IS NOT NULL ORDER BY customer_state"
    )).fetchall()]

    export_data = {"states": states, "by_state": {"ALL": fetch_for_state(conn, "ALL")}}
    for st in states:
        export_data["by_state"][st] = fetch_for_state(conn, st)

with open("static/data/dashboard_data.json", "w") as f:
    json.dump(export_data, f)

print("✅ Exported static/data/dashboard_data.json successfully!")