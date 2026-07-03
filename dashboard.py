import streamlit as st
import duckdb
import plotly.express as px
import pandas as pd

# Set page configuration
st.set_page_config(page_title="Shipping Operations Dashboard", layout="wide")
st.title("🚚 Shipping Operations & Driver Performance Dashboard")

# Define connection to the DuckDB database file
DB_PATH = "egy_shipping_warehouse.db"

# Load data from DuckDB
@st.cache_data(ttl=60) # Refresh cache every 60 seconds
def load_dashboard_data():
    conn = duckdb.connect(DB_PATH, read_only=True)
    
    # Query 1: High-level KPIs
    kpi_query = """
        SELECT 
            COUNT(order_id) as total_orders,
            SUM(shipping_fees) as total_fees,
            SUM(cod_amount) as total_cod
        FROM main.stg_shipping_data
    """
    df_kpi = conn.execute(kpi_query).df()
    
    # Query 2: Driver Performance Breakdown
    driver_query = """
        SELECT 
            driver_id,
            COUNT(order_id) as total_assigned,
            COUNT(CASE WHEN order_status = 'Delivered' THEN 1 END) as completed_orders,
            ROUND(COUNT(CASE WHEN order_status = 'Delivered' THEN 1 END) * 100.0 / COUNT(order_id), 2) as success_rate
        FROM main.stg_shipping_data
        GROUP BY driver_id
        ORDER BY completed_orders DESC
    """
    df_driver = conn.execute(driver_query).df()
    
    # Query 3: Geographical Distribution
    geo_query = """
        SELECT 
            governorate,
            COUNT(order_id) as order_count,
            SUM(shipping_fees) as total_revenue
        FROM main.stg_shipping_data
        GROUP BY governorate
        ORDER BY order_count DESC
    """
    df_geo = conn.execute(geo_query).df()
    
    conn.close()
    return df_kpi, df_driver, df_geo

# Fetch data
try:
    df_kpi, df_driver, df_geo = load_dashboard_data()

    # ---------------------------------------------------------
    # ROW 1: Key Performance Indicators (KPIs)
    # ---------------------------------------------------------
    col1, col2, col3 = st.columns(3)
    col1.metric("Total Orders Processed", f"{df_kpi['total_orders'][0]:,}")
    col2.metric("Total Shipping Revenue", f"{df_kpi['total_fees'][0]:,} EGP")
    col3.metric("Total COD Amount Collected", f"{df_kpi['total_cod'][0]:,} EGP")

    st.markdown("---")

    # ---------------------------------------------------------
    # ROW 2: Charts & Insights
    # ---------------------------------------------------------
    col_left, col_right = st.columns(2)

    with col_left:
        st.subheader("🏅 Top Drivers by Completed Orders")
        fig_driver = px.bar(
            df_driver.head(10), 
            x="driver_id", 
            y="completed_orders",
            text="success_rate",
            labels={"completed_orders": "Completed Orders", "driver_id": "Driver ID"},
            color="success_rate",
            color_continuous_scale="Viridis"
        )
        fig_driver.update_traces(texttemplate='%{text}% success', textposition='outside')
        st.plotly_chart(fig_driver, use_container_width=True)

    with col_right:
        st.subheader("📍 Orders Distribution by Governorate")
        fig_geo = px.pie(
            df_geo, 
            values="order_count", 
            names="governorate", 
            hole=0.4,
            color_discrete_sequence=px.colors.sequential.RdBu
        )
        st.plotly_chart(fig_geo, use_container_width=True)

    # ---------------------------------------------------------
    # ROW 3: Detailed Data Table
    # ---------------------------------------------------------
    st.subheader("📊 Detailed Driver Performance Leaderboard")
    st.dataframe(df_driver, use_container_width=True)

except Exception as e:
    st.error(f"Could not connect to the database or find tables. Error: {e}")
    st.info("Make sure dbt has run successfully at least once and created the tables.")