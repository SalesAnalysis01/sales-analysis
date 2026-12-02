import os
import json
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from sqlalchemy import text
from db_connection import get_engine, DB_NAME

CHART_DIR = os.path.join("python_analysis", "charts")
os.makedirs(CHART_DIR, exist_ok=True)

sns.set_theme(style="whitegrid")


def detect_tables(engine):
    """Auto-detects exact table names in sales_analysis_db."""
    with engine.connect() as conn:
        rows = conn.execute(
            text("SELECT TABLE_NAME FROM INFORMATION_SCHEMA.TABLES WHERE TABLE_SCHEMA = :db"),
            {"db": DB_NAME},
        ).fetchall()
    all_tables = [r[0] for r in rows]

    def find_table(candidates, keyword):
        for c in candidates:
            if c in all_tables:
                return c
        for t in all_tables:
            if keyword in t.lower() and "staging" not in t.lower() and "view" not in t.lower():
                return t
        return None

    tables = {
        "orders": "orders",
        "payments": "payments",
        "products": "products",
        "reviews": "reviews",
        "sellers": "sellers",
        "customers": find_table(["customers", "customer"], "customer"),
        "order_items": find_table(["order_items", "items"], "item"),
        "translation": find_table(
            ["category_translation", "product_category_name_translation", "categories"],
            "translat",
        ),
    }
    print("📌 Detected tables:", tables)
    return tables


def run_eda():
    engine = get_engine()
    t = detect_tables(engine)

    print("⏳ Fetching data from MySQL...")

    # 1. Orders + Payments + Customers
    q_orders = f"""
        SELECT 
            o.order_id,
            o.customer_id,
            c.customer_unique_id,
            c.customer_state,
            o.order_status,
            o.order_purchase_timestamp,
            o.order_delivered_customer_date,
            o.order_estimated_delivery_date,
            p.payment_type,
            p.payment_value
        FROM {t['orders']} o
        LEFT JOIN {t['payments']} p ON o.order_id = p.order_id
        LEFT JOIN {t['customers']} c ON o.customer_id = c.customer_id
    """
    df_orders = pd.read_sql(q_orders, engine)

    # 2. Product Categories + Revenue
    if t["translation"]:
        q_categories = f"""
            SELECT 
                COALESCE(tr.product_category_name_english, pr.product_category_name, 'Unknown') AS category,
                COUNT(i.order_id) AS total_items_sold,
                SUM(i.price) AS total_revenue
            FROM {t['order_items']} i
            JOIN {t['products']} pr ON i.product_id = pr.product_id
            LEFT JOIN {t['translation']} tr ON pr.product_category_name = tr.product_category_name
            GROUP BY category
            ORDER BY total_revenue DESC
        """
    else:
        q_categories = f"""
            SELECT 
                COALESCE(pr.product_category_name, 'Unknown') AS category,
                COUNT(i.order_id) AS total_items_sold,
                SUM(i.price) AS total_revenue
            FROM {t['order_items']} i
            JOIN {t['products']} pr ON i.product_id = pr.product_id
            GROUP BY category
            ORDER BY total_revenue DESC
        """
    df_categories = pd.read_sql(q_categories, engine)

    # 3. Delivery Performance vs Review Score
    q_reviews = f"""
        SELECT 
            o.order_id,
            o.order_delivered_customer_date,
            o.order_estimated_delivery_date,
            r.review_score
        FROM {t['orders']} o
        JOIN {t['reviews']} r ON o.order_id = r.order_id
        WHERE o.order_status = 'delivered'
          AND o.order_delivered_customer_date IS NOT NULL
          AND o.order_estimated_delivery_date IS NOT NULL
    """
    df_reviews = pd.read_sql(q_reviews, engine)
    print("✅ Data fetched successfully!\n")

    # --- DATA CLEANING & DATE CONVERSION ---
    for col in ["order_purchase_timestamp", "order_delivered_customer_date", "order_estimated_delivery_date"]:
        df_orders[col] = pd.to_datetime(df_orders[col], errors="coerce")

    df_reviews["order_delivered_customer_date"] = pd.to_datetime(df_reviews["order_delivered_customer_date"], errors="coerce")
    df_reviews["order_estimated_delivery_date"] = pd.to_datetime(df_reviews["order_estimated_delivery_date"], errors="coerce")

    # --- KPI CALCULATIONS ---
    total_revenue = float(df_orders["payment_value"].sum())
    total_orders = int(df_orders["order_id"].nunique())
    aov = total_revenue / total_orders if total_orders else 0.0

    cust_counts = df_orders.groupby("customer_unique_id")["order_id"].nunique()
    repeat_customers = int((cust_counts > 1).sum())
    repeat_rate = (repeat_customers / len(cust_counts)) * 100 if len(cust_counts) else 0.0

    df_reviews["is_late"] = df_reviews["order_delivered_customer_date"] > df_reviews["order_estimated_delivery_date"]
    late_delivery_pct = float(df_reviews["is_late"].mean() * 100)
    avg_score_ontime = float(df_reviews[~df_reviews["is_late"]]["review_score"].mean())
    avg_score_late = float(df_reviews[df_reviews["is_late"]]["review_score"].mean())

    kpis = {
        "total_revenue": round(total_revenue, 2),
        "total_orders": total_orders,
        "average_order_value": round(aov, 2),
        "repeat_customer_rate_pct": round(repeat_rate, 2),
        "repeat_customers": repeat_customers,
        "late_delivery_rate_pct": round(late_delivery_pct, 2),
        "avg_review_ontime": round(avg_score_ontime, 2),
        "avg_review_late": round(avg_score_late, 2),
        "top_category": df_categories.iloc[0]["category"] if not df_categories.empty else "N/A",
    }

    with open(os.path.join("python_analysis", "kpi_summary.json"), "w") as f:
        json.dump(kpis, f, indent=4)

    print("================ KEY BUSINESS KPIs ================")
    print(f"Total Revenue          : R$ {total_revenue:,.2f}")
    print(f"Total Unique Orders    : {total_orders:,}")
    print(f"Average Order Value    : R$ {aov:,.2f}")
    print(f"Repeat Customer Rate   : {repeat_rate:.2f}% ({repeat_customers:,} repeat buyers)")
    print(f"Late Delivery Rate     : {late_delivery_pct:.2f}%")
    print(f"Avg Review (On-Time)   : {avg_score_ontime:.2f} / 5.0")
    print(f"Avg Review (Late)      : {avg_score_late:.2f} / 5.0")
    print(f"Top Category           : {kpis['top_category']}")
    print("===================================================\n")

    # --- CHART 1: Monthly Sales Trend ---
    df_orders["year_month"] = df_orders["order_purchase_timestamp"].dt.to_period("M").astype(str)
    monthly_sales = (
        df_orders.dropna(subset=["year_month"])
        .groupby("year_month")["payment_value"]
        .sum()
        .reset_index()
        .sort_values("year_month")
    )
    plt.figure(figsize=(12, 5))
    sns.lineplot(data=monthly_sales, x="year_month", y="payment_value", marker="o", color="#2563eb")
    plt.title("Monthly Sales Revenue Trend", fontsize=14, fontweight="bold")
    plt.xlabel("Month")
    plt.ylabel("Revenue (R$)")
    plt.xticks(rotation=45)
    plt.tight_layout()
    plt.savefig(os.path.join(CHART_DIR, "01_monthly_sales_trend.png"), dpi=150)
    plt.close()

    # --- CHART 2: Top 10 Product Categories ---
    top_10_cat = df_categories.head(10)
    plt.figure(figsize=(10, 6))
    sns.barplot(data=top_10_cat, x="total_revenue", y="category", hue="category", palette="viridis", legend=False)
    plt.title("Top 10 Product Categories by Revenue", fontsize=14, fontweight="bold")
    plt.xlabel("Total Revenue (R$)")
    plt.ylabel("Product Category")
    plt.tight_layout()
    plt.savefig(os.path.join(CHART_DIR, "02_top_10_categories.png"), dpi=150)
    plt.close()

    # --- CHART 3: Payment Methods ---
    payment_counts = df_orders["payment_type"].value_counts().reset_index()
    payment_counts.columns = ["payment_type", "count"]
    plt.figure(figsize=(8, 5))
    sns.barplot(data=payment_counts, x="payment_type", y="count", hue="payment_type", palette="coolwarm", legend=False)
    plt.title("Order Volume by Payment Method", fontsize=14, fontweight="bold")
    plt.xlabel("Payment Method")
    plt.ylabel("Number of Transactions")
    plt.tight_layout()
    plt.savefig(os.path.join(CHART_DIR, "03_payment_methods.png"), dpi=150)
    plt.close()

    # --- CHART 4: Delivery Timeliness vs Review Score ---
    delivery_impact = pd.DataFrame({
        "Delivery Status": ["On-Time Delivery", "Late Delivery"],
        "Average Review Score": [avg_score_ontime, avg_score_late],
    })
    plt.figure(figsize=(7, 5))
    sns.barplot(
        data=delivery_impact,
        x="Delivery Status",
        y="Average Review Score",
        hue="Delivery Status",
        palette=["#16a34a", "#dc2626"],
        legend=False,
    )
    plt.ylim(0, 5)
    plt.title("Impact of Delivery Timeliness on Customer Reviews", fontsize=14, fontweight="bold")
    plt.ylabel("Average Review Score (1-5)")
    plt.tight_layout()
    plt.savefig(os.path.join(CHART_DIR, "04_delivery_vs_review_score.png"), dpi=150)
    plt.close()

    # --- CHART 5: Top 10 Customer States ---
    state_sales = (
        df_orders.groupby("customer_state")["payment_value"]
        .sum()
        .sort_values(ascending=False)
        .head(10)
        .reset_index()
    )
    plt.figure(figsize=(10, 5))
    sns.barplot(data=state_sales, x="customer_state", y="payment_value", hue="customer_state", palette="magma", legend=False)
    plt.title("Top 10 Customer States by Revenue", fontsize=14, fontweight="bold")
    plt.xlabel("State")
    plt.ylabel("Total Revenue (R$)")
    plt.tight_layout()
    plt.savefig(os.path.join(CHART_DIR, "05_top_10_customer_states.png"), dpi=150)
    plt.close()

    print(f"✅ All 5 charts saved in: {CHART_DIR}/")
    print("✅ KPI summary saved in: python_analysis/kpi_summary.json")


if __name__ == "__main__":
    run_eda()