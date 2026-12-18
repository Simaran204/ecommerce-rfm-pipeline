import os
import pandas as pd
import psycopg2
from psycopg2.extras import execute_values
from dotenv import load_dotenv

# Load DB_URL from .env file
load_dotenv()
DB_URL = os.getenv("DB_URL")

PROCESSED_DIR = os.path.join("data", "processed")


def upsert_customers(cur, df: pd.DataFrame) -> None:
    query = """
        INSERT INTO dim_customers (customer_id, full_name, email, region, signup_date)
        VALUES %s
        ON CONFLICT (customer_id) DO UPDATE SET
            full_name   = EXCLUDED.full_name,
            email       = EXCLUDED.email,
            region      = EXCLUDED.region,
            signup_date = EXCLUDED.signup_date;
    """
    rows = list(df[["customer_id", "full_name", "email", "region", "signup_date"]].itertuples(index=False, name=None))
    execute_values(cur, query, rows)
    print(f" - dim_customers upserted: {len(rows)} rows")


def upsert_products(cur, df: pd.DataFrame) -> None:
    query = """
        INSERT INTO dim_products (product_id, product_name, category, unit_price)
        VALUES %s
        ON CONFLICT (product_id) DO UPDATE SET
            product_name = EXCLUDED.product_name,
            category     = EXCLUDED.category,
            unit_price   = EXCLUDED.unit_price;
    """
    rows = list(df[["product_id", "product_name", "category", "unit_price"]].itertuples(index=False, name=None))
    execute_values(cur, query, rows)
    print(f" - dim_products upserted:  {len(rows)} rows")


def upsert_orders(cur, df: pd.DataFrame) -> None:
    query = """
        INSERT INTO fact_orders (
            order_id, customer_id, product_id, order_date,
            quantity, total_amount, status, is_anomaly
        )
        VALUES %s
        ON CONFLICT (order_id) DO UPDATE SET
            customer_id  = EXCLUDED.customer_id,
            product_id   = EXCLUDED.product_id,
            order_date   = EXCLUDED.order_date,
            quantity     = EXCLUDED.quantity,
            total_amount = EXCLUDED.total_amount,
            status       = EXCLUDED.status,
            is_anomaly   = EXCLUDED.is_anomaly,
            loaded_at    = CURRENT_TIMESTAMP;
    """
    cols = [
        "order_id", "customer_id", "product_id", "order_date",
        "quantity", "total_amount", "status", "is_anomaly"
    ]
    rows = list(df[cols].itertuples(index=False, name=None))
    execute_values(cur, query, rows)
    print(f" - fact_orders upserted:   {len(rows)} rows")


def main() -> None:
    if not DB_URL:
        raise ValueError("DB_URL not found. Make sure your .env file exists in the project root.")

    customers_df = pd.read_csv(os.path.join(PROCESSED_DIR, "customers_clean.csv"))
    products_df = pd.read_csv(os.path.join(PROCESSED_DIR, "products_clean.csv"))
    orders_df = pd.read_csv(os.path.join(PROCESSED_DIR, "orders_clean.csv"))

    # Ensure boolean type is Python bool for psycopg2
    orders_df["is_anomaly"] = orders_df["is_anomaly"].astype(bool)

    print("Connecting to PostgreSQL and loading data...")
    conn = psycopg2.connect(DB_URL)
    try:
        with conn:
            with conn.cursor() as cur:
                # Order matters because fact_orders references dim_customers and dim_products
                upsert_customers(cur, customers_df)
                upsert_products(cur, products_df)
                upsert_orders(cur, orders_df)
        print("\nLoad completed successfully!")
    finally:
        conn.close()


if __name__ == "__main__":
    main()