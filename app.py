import streamlit as st
import pandas as pd
from sqlalchemy import create_engine
from sqlalchemy.engine import URL
import mysql.connector
import  queries
import matplotlib.pyplot as plt
import numpy as np
from dotenv import load_dotenv
import plotly.express as px

url = URL.create(
    "mysql+pymysql",
    username="root",
    password="gokul1120", 
    host="localhost",
    port=3306,
    database="project_db"
)
engine = create_engine(url)

# Sidebar Navigation
st.sidebar.title("🛒 Olist Analytics")
st.sidebar.markdown("Navigate across business metrics:")
section = st.sidebar.radio(
    "Dashboard Sections",
    [
        "1. Business Overview",
        "2. Sales Analysis",
        "3. Customer Analysis",
        "5. Delivery Analysis",
        "6. Customer Experience",
    ],
)

st.sidebar.divider()
if st.sidebar.button("🔄 Refresh Data Cache"):
    st.cache_data.clear()
    st.rerun()

st.set_page_config(page_title="E-Commerce Business Overview", layout="wide")
st.title("project_db")
st.caption("Explore delivered orders across sales, customers, sellers and delivery performance.")

# 1. BUSINESS OVERVIEW
st.title("📊 1. Business Overview")
st.markdown("High-level marketplace KPIs for delivered orders.")
query = """
SELECT 
    ROUND(SUM(oi.price + oi.freight_value), 2) AS total_revenue,
    COUNT(DISTINCT o.order_id) AS total_orders,
    COUNT(DISTINCT c.customer_unique_id) AS total_customers,
    COUNT(DISTINCT s.seller_id) AS total_sellers,
    ROUND(SUM(oi.price + oi.freight_value) / COUNT(DISTINCT o.order_id), 2) AS avg_order_value,
    ROUND(AVG(r.review_score), 2) AS avg_review_score
FROM orders o
LEFT JOIN order_items oi ON o.order_id = oi.order_id
LEFT JOIN customers c ON o.customer_id = c.customer_id
LEFT JOIN sellers s ON oi.seller_id = s.seller_id
LEFT JOIN order_reviews r ON o.order_id = r.order_id
WHERE o.order_status = 'delivered';
"""

df=pd.read_sql(query,engine)
metrics = df.iloc[0]

# Row 1: Core Volume & Revenue
col1, col2, col3 = st.columns(3)
col1.metric("Total Revenue", f"R$ {metrics['total_revenue']:,.2f}")
col2.metric("Total Orders", f"{int(metrics['total_orders']):,}")
col3.metric("Average Order Value", f"R$ {metrics['avg_order_value']:,.2f}")

st.divider()

# Row 2: Marketplace & Satisfaction
col4, col5, col6 = st.columns(3)
col4.metric("Total Customers", f"{int(metrics['total_customers']):,}")
col5.metric("Total Sellers", f"{int(metrics['total_sellers']):,}")
col6.metric("Average Review Score", f"{metrics['avg_review_score']:.2f} / 5.0 ⭐")

st.title("📈 2. Sales Analysis")
# --- 1. Monthly Revenue Trend ---
st.subheader("Monthly Revenue Trend")
query_monthly = """
SELECT 
    DATE_FORMAT(o.order_purchase_timestamp, '%%Y-%%m') AS order_month,
    ROUND(SUM(oi.price), 2) AS monthly_revenue
FROM orders o
JOIN order_items oi ON o.order_id = oi.order_id
WHERE o.order_status = 'delivered'
GROUP BY order_month
ORDER BY order_month;
"""
df_monthly = pd.read_sql(query_monthly, engine)
fig_monthly = px.line(df_monthly, x="order_month", y="monthly_revenue", markers=True,
                      labels={"order_month": "Month", "monthly_revenue": "Revenue"})
st.plotly_chart(fig_monthly, use_container_width=True)

# --- 2. Revenue by Category & Top Products ---
col1, col2 = st.columns(2)

with col1:
    st.subheader("Top 10 Categories by Revenue")
    query_cat = """
    SELECT 
        COALESCE(t.product_category_name_english, p.product_category_name, 'Unknown') AS category,
        ROUND(SUM(oi.price), 2) AS total_revenue
    FROM order_items oi
    JOIN products p ON oi.product_id = p.product_id
    LEFT JOIN category_name t 
        ON p.product_category_name = t.product_category_name
    JOIN orders o ON oi.order_id = o.order_id
    WHERE o.order_status = 'delivered'
    GROUP BY category
    ORDER BY total_revenue DESC
    LIMIT 10;
    """
    df_cat = pd.read_sql(query_cat, engine)
    fig_cat = px.bar(df_cat, x="total_revenue", y="category", orientation="h",
                     labels={"total_revenue": "Revenue", "category": "Category"})
    fig_cat.update_layout(yaxis={'categoryorder': 'total ascending'})
    st.plotly_chart(fig_cat, use_container_width=True)

with col2:
    st.subheader("Top 10 Selling Products")
    query_prod = """
    SELECT 
        LEFT(oi.product_id, 8) AS short_product_id,
        COALESCE(t.product_category_name_english, 'Unknown') AS category,
        COUNT(oi.order_item_id) AS units_sold,
        ROUND(SUM(oi.price), 2) AS total_revenue
    FROM order_items oi
    JOIN products p ON oi.product_id = p.product_id
    LEFT JOIN category_name t 
        ON p.product_category_name = t.product_category_name
    JOIN orders o ON oi.order_id = o.order_id
    WHERE o.order_status = 'delivered'
    GROUP BY oi.product_id, category
    ORDER BY total_revenue DESC
    LIMIT 10;
    """
    df_prod = pd.read_sql(query_prod, engine)
    st.dataframe(df_prod, use_container_width=True)

# --- 4. Sales by state ---
st.subheader("Sales by State")
query_loc = """
SELECT 
    c.customer_state AS state,
    ROUND(SUM(oi.price), 2) AS total_revenue
FROM orders o
JOIN customers c ON o.customer_id = c.customer_id
JOIN order_items oi ON o.order_id = oi.order_id
WHERE o.order_status = 'delivered'
GROUP BY c.customer_state
ORDER BY total_revenue DESC;
"""
df_loc = pd.read_sql(query_loc, engine)
fig_loc = px.bar(df_loc, x="state", y="total_revenue",
                 labels={"state": "State", "total_revenue": "Revenue"})
st.plotly_chart(fig_loc, use_container_width=True)


st.title("👥 3. Customer Analysis")
# --- Row 1: Customer Distribution & Repeat vs. New ---
col1, col2 = st.columns(2)

with col1:
    st.subheader("Customer Distribution by State")
    query_dist = """
    SELECT 
        customer_state AS state,
        COUNT(DISTINCT customer_unique_id) AS customer_count
    FROM customers
    GROUP BY customer_state
    ORDER BY customer_count DESC
    LIMIT 10;
    """
    df_dist = pd.read_sql(query_dist, engine)
    fig_dist = px.bar(
        df_dist, 
        x="state", 
        y="customer_count",
        labels={"state": "State", "customer_count": "Unique Customers"}
    )
    st.plotly_chart(fig_dist, use_container_width=True)

with col2:
    st.subheader("Repeat vs. New Customers")
    query_repeat = """
    WITH customer_orders AS (
        SELECT 
            c.customer_unique_id,
            COUNT(DISTINCT o.order_id) AS order_count
        FROM customers c
        JOIN orders o ON c.customer_id = o.customer_id
        WHERE o.order_status = 'delivered'
        GROUP BY c.customer_unique_id
    )
    SELECT 
        CASE 
            WHEN order_count > 1 THEN 'Repeat Customer'
            ELSE 'New (One-Time) Customer'
        END AS customer_type,
        COUNT(*) AS customer_count
    FROM customer_orders
    GROUP BY customer_type;
    """
    df_repeat = pd.read_sql(query_repeat, engine)
    fig_repeat = px.pie(
        df_repeat, 
        names="customer_type", 
        values="customer_count",
        hole=0.4
    )
    st.plotly_chart(fig_repeat, use_container_width=True)

# --- Row 2: Customer Spending & Top Customers ---
col3, col4 = st.columns(2)

with col3:
    st.subheader("Customer Spending Distribution")
    query_spend = """
    SELECT 
        ROUND(SUM(oi.price + oi.freight_value), 2) AS total_spent
    FROM customers c
    JOIN orders o ON c.customer_id = o.customer_id
    JOIN order_items oi ON o.order_id = oi.order_id
    WHERE o.order_status = 'delivered'
    GROUP BY c.customer_unique_id
    HAVING total_spent <= 1000; -- Filtered to remove extreme outliers for cleaner visualization
    """
    df_spend = pd.read_sql(query_spend, engine)
    fig_spend = px.histogram(
        df_spend, 
        x="total_spent", 
        nbins=30,
        labels={"total_spent": "Total Spend (R$)"}
    )
    st.plotly_chart(fig_spend, use_container_width=True)

with col4:
    st.subheader("Top 10 Customers by Spend")
    query_top_cust = """
    SELECT 
        LEFT(c.customer_unique_id, 10) AS customer_id,
        c.customer_state AS state,
        COUNT(DISTINCT o.order_id) AS total_orders,
        ROUND(SUM(oi.price + oi.freight_value), 2) AS total_spent
    FROM customers c
    JOIN orders o ON c.customer_id = o.customer_id
    JOIN order_items oi ON o.order_id = oi.order_id
    WHERE o.order_status = 'delivered'
    GROUP BY c.customer_unique_id, c.customer_state
    ORDER BY total_spent DESC
    LIMIT 10;
    """
    df_top_cust = pd.read_sql(query_top_cust, engine)
    st.dataframe(df_top_cust, use_container_width=True)


st.title("🚚 5. Delivery & Logistics Analysis")

# --- Top Row: Delivery KPI Cards ---
query_deliv_kpi = """
SELECT 
    ROUND(AVG(DATEDIFF(order_delivered_customer_date, order_purchase_timestamp)), 1) AS avg_delivery_days,
    ROUND(AVG(DATEDIFF(order_estimated_delivery_date, order_delivered_customer_date)), 1) AS avg_days_early,
    ROUND(
        SUM(CASE WHEN order_delivered_customer_date <= order_estimated_delivery_date THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 
        2
    ) AS on_time_rate_pct
FROM orders
WHERE order_status = 'delivered'
  AND order_delivered_customer_date IS NOT NULL
  AND order_estimated_delivery_date IS NOT NULL;
"""
df_deliv_kpi = pd.read_sql(query_deliv_kpi, engine).iloc[0]

k1, k2, k3 = st.columns(3)
k1.metric("Avg. Delivery Time", f"{df_deliv_kpi['avg_delivery_days']} Days")
k2.metric("On-Time Delivery Rate", f"{df_deliv_kpi['on_time_rate_pct']}%")
k3.metric("Avg. Buffer Before Estimate", f"{df_deliv_kpi['avg_days_early']} Days Early")

st.divider()

# --- Middle Row: On-Time vs Late & Delay Impact on Reviews ---
col1, col2 = st.columns(2)

with col1:
    st.subheader("On-Time vs. Late Deliveries")
    query_status = """
    SELECT 
        CASE 
            WHEN order_delivered_customer_date <= order_estimated_delivery_date THEN 'On-Time / Early'
            ELSE 'Late Delivery'
        END AS delivery_status,
        COUNT(DISTINCT order_id) AS total_orders
    FROM orders
    WHERE order_status = 'delivered'
      AND order_delivered_customer_date IS NOT NULL
      AND order_estimated_delivery_date IS NOT NULL
    GROUP BY delivery_status;
    """
    df_status = pd.read_sql(query_status, engine)
    fig_status = px.pie(
        df_status,
        names="delivery_status",
        values="total_orders",
        hole=0.4,
        color="delivery_status",
        color_discrete_map={"On-Time / Early": "#2ecc71", "Late Delivery": "#e74c3c"}
    )
    st.plotly_chart(fig_status, use_container_width=True)

with col2:
    st.subheader("Impact of Delivery Delay on Review Score")
    query_delay_review = """
    SELECT 
        CASE 
            WHEN DATEDIFF(o.order_delivered_customer_date, o.order_estimated_delivery_date) <= 0 THEN 'On-Time / Early'
            WHEN DATEDIFF(o.order_delivered_customer_date, o.order_estimated_delivery_date) BETWEEN 1 AND 3 THEN '1–3 Days Late'
            WHEN DATEDIFF(o.order_delivered_customer_date, o.order_estimated_delivery_date) BETWEEN 4 AND 7 THEN '4–7 Days Late'
            ELSE '8+ Days Late'
        END AS delay_bucket,
        COUNT(DISTINCT o.order_id) AS order_count,
        ROUND(AVG(r.review_score), 2) AS avg_review_score
    FROM orders o
    JOIN order_reviews r ON o.order_id = r.order_id
    WHERE o.order_status = 'delivered'
      AND o.order_delivered_customer_date IS NOT NULL
      AND o.order_estimated_delivery_date IS NOT NULL
    GROUP BY delay_bucket;
    """
    df_delay_review = pd.read_sql(query_delay_review, engine)
    
    # Enforce logical chronological order for delay buckets
    bucket_order = ["On-Time / Early", "1–3 Days Late", "4–7 Days Late", "8+ Days Late"]
    df_delay_review["delay_bucket"] = pd.Categorical(
        df_delay_review["delay_bucket"], categories=bucket_order, ordered=True
    )
    df_delay_review = df_delay_review.sort_values("delay_bucket")

    fig_delay = px.bar(
        df_delay_review,
        x="delay_bucket",
        y="avg_review_score",
        text="avg_review_score",
        hover_data=["order_count"],
        labels={"delay_bucket": "Delivery Timeliness", "avg_review_score": "Avg. Review Score (1–5)"}
    )
    fig_delay.update_yaxes(range=[0, 5.2])
    st.plotly_chart(fig_delay, use_container_width=True)

# --- Bottom Row: Slowest States by Delivery Time ---
st.subheader("Top 10 States with Longest Average Delivery Time")
query_state_deliv = """
SELECT 
    c.customer_state AS state,
    COUNT(DISTINCT o.order_id) AS total_orders,
    ROUND(AVG(DATEDIFF(o.order_delivered_customer_date, o.order_purchase_timestamp)), 1) AS avg_delivery_days
FROM orders o
JOIN customers c ON o.customer_id = c.customer_id
WHERE o.order_status = 'delivered'
  AND o.order_delivered_customer_date IS NOT NULL
GROUP BY c.customer_state
ORDER BY avg_delivery_days DESC
LIMIT 10;
"""
df_state_deliv = pd.read_sql(query_state_deliv, engine)
fig_state_deliv = px.bar(
    df_state_deliv,
    x="state",
    y="avg_delivery_days",
    hover_data=["total_orders"],
    labels={"state": "Customer State", "avg_delivery_days": "Avg. Delivery Days"}
)
st.plotly_chart(fig_state_deliv, use_container_width=True)

st.title("💳 6. Payment & Installment Analysis")
# --- Row 1: Payment Methods Breakdown & Split Payments ---
col1, col2 = st.columns(2)

with col1:
    st.subheader("Revenue & Orders by Payment Method")
    query_pay_type = """
    SELECT 
        payment_type,
        COUNT(DISTINCT order_id) AS total_orders,
        ROUND(SUM(payment_value), 2) AS total_payment_value,
        ROUND(AVG(payment_value), 2) AS avg_payment_value
    FROM order_payment
    WHERE payment_type != 'not_defined'
    GROUP BY payment_type
    ORDER BY total_payment_value DESC;
    """
    df_pay_type = pd.read_sql(query_pay_type, engine)
    df_pay_type["payment_type"] = df_pay_type["payment_type"].str.replace("_", " ").str.title()

    fig_pay_type = px.bar(
        df_pay_type,
        x="payment_type",
        y="total_payment_value",
        text="total_orders",
        hover_data=["avg_payment_value"],
        labels={
            "payment_type": "Payment Method",
            "total_payment_value": "Total Revenue (R$)",
            "total_orders": "Orders"
        }
    )
    fig_pay_type.update_traces(texttemplate="%{text:,} orders", textposition="outside")
    st.plotly_chart(fig_pay_type, use_container_width=True)

with col2:
    st.subheader("Single vs. Split Payments")
    query_split = """
    WITH order_pay_counts AS (
        SELECT 
            order_id,
            MAX(payment_sequential) AS payment_parts
        FROM order_payment
        GROUP BY order_id
    )
    SELECT 
        CASE 
            WHEN payment_parts = 1 THEN 'Single Payment'
            ELSE 'Split / Multiple Payments'
        END AS payment_structure,
        COUNT(order_id) AS total_orders
    FROM order_pay_counts
    GROUP BY payment_structure;
    """
    df_split = pd.read_sql(query_split, engine)
    fig_split = px.pie(
        df_split,
        names="payment_structure",
        values="total_orders",
        hole=0.4
    )
    st.plotly_chart(fig_split, use_container_width=True)

# --- Row 2: Installment Usage & Average Spend by Installment ---
col3, col4 = st.columns(2)

with col3:
    st.subheader("Credit Card Installments Distribution")
    query_inst = """
    SELECT 
        payment_installments AS installments,
        COUNT(DISTINCT order_id) AS order_count,
        ROUND(AVG(payment_value), 2) AS avg_order_value
    FROM order_payment
    WHERE payment_type = 'credit_card'
      AND payment_installments > 0
    GROUP BY payment_installments
    ORDER BY payment_installments;
    """
    df_inst = pd.read_sql(query_inst, engine)
    fig_inst = px.bar(
        df_inst,
        x="installments",
        y="order_count",
        labels={"installments": "Number of Installments", "order_count": "Total Orders"}
    )
    fig_inst.update_xaxes(dtick=1)
    st.plotly_chart(fig_inst, use_container_width=True)

with col4:
    st.subheader("Average Order Value by Installment Count")
    fig_inst_val = px.line(
        df_inst,
        x="installments",
        y="avg_order_value",
        markers=True,
        labels={"installments": "Number of Installments", "avg_order_value": "Avg. Payment Value (R$)"}
    )
    fig_inst_val.update_xaxes(dtick=1)
    st.plotly_chart(fig_inst_val, use_container_width=True)


with st.expander("🔍 Key Business Insights (observation → Interpretation → Business Impact)", expanded=True):
    # indent the content inside the expander here
 st.markdown("""
    - **Delivery & Satisfaction:** Delayed orders receive sharply lower review scores (dropping below 2.0 stars after 8+ days late), proving that on-time fulfillment is the primary driver of customer satisfaction.
    - **Customer Retention:** Over 96% of buyers purchase only once; introducing post-purchase vouchers or loyalty incentives represents the highest-ROI growth lever.
    - **Payment & Basket Size:** Higher installment counts correlate strongly with higher Average Order Value, indicating that flexible credit options unlock big-ticket purchases.
    - **Geographic Concentration:** Both sellers and buyers are heavily concentrated in São Paulo (SP), creating longer transit times and higher freight costs for northern states.
    """)