import os
import numpy as np
import pandas as pd

SEED = 42
np.random.seed(SEED)
rng = np.random.default_rng(SEED)

RAW_DIR = os.path.join("data", "raw")
os.makedirs(RAW_DIR, exist_ok=True)


def generate_customers(n_customers: int = 1000) -> pd.DataFrame:
    regions = ["West", "North", "South", "East", None]  # includes missing values
    start_date = np.datetime64("2024-01-01")
    signup_offsets = rng.integers(0, 700, size=n_customers)

    df = pd.DataFrame({
        "customer_id": [f"CUST-{i:04d}" for i in range(1, n_customers + 1)],
        "full_name": [f"Customer {i}" for i in range(1, n_customers + 1)],
        "email": [f"user{i}@example.com" for i in range(1, n_customers + 1)],
        "region": rng.choice(regions, size=n_customers, p=[0.28, 0.25, 0.25, 0.17, 0.05]),
        "signup_date": (start_date + signup_offsets.astype("timedelta64[D]")).astype(str),
    })
    return df


def generate_products(n_products: int = 30) -> pd.DataFrame:
    categories = ["Electronics", "Apparel", "Home & Kitchen", "Beauty", "Sports"]
    df = pd.DataFrame({
        "product_id": [f"PROD-{i:03d}" for i in range(1, n_products + 1)],
        "product_name": [f"Product {i}" for i in range(1, n_products + 1)],
        "category": rng.choice(categories, size=n_products),
        "unit_price": np.round(rng.uniform(199, 4999, size=n_products), 2),
    })
    return df


def generate_orders(
    customers: pd.DataFrame, products: pd.DataFrame, n_orders: int = 6000
) -> pd.DataFrame:
    # Weighted probabilities so some customers are frequent buyers & others churn
    cust_ids = customers["customer_id"].values
    weights = rng.lognormal(mean=0.0, sigma=1.1, size=len(cust_ids))
    weights /= weights.sum()

    selected_customers = rng.choice(cust_ids, size=n_orders, p=weights)
    selected_products = rng.choice(products["product_id"].values, size=n_orders)
    price_map = products.set_index("product_id")["unit_price"].to_dict()

    quantities = rng.integers(1, 5, size=n_orders)
    unit_prices = np.array([price_map[p] for p in selected_products])
    total_amounts = np.round(quantities * unit_prices, 2)

    base_date = np.datetime64("2024-06-01")
    date_offsets = rng.integers(0, 900, size=n_orders)
    order_dates = base_date + date_offsets.astype("timedelta64[D]")

    statuses = rng.choice(
        ["completed", "returned", "cancelled"], size=n_orders, p=[0.88, 0.07, 0.05]
    )

    df = pd.DataFrame({
        "order_id": [f"ORD-{i:06d}" for i in range(1, n_orders + 1)],
        "customer_id": selected_customers,
        "product_id": selected_products,
        "order_date": pd.to_datetime(order_dates).strftime("%Y-%m-%d"),
        "quantity": quantities,
        "total_amount": total_amounts,
        "status": statuses,
    })

    # --- Inject Realistic Messy Data ---
    # 1. Negative amounts for some returns
    return_idx = df[df["status"] == "returned"].sample(frac=0.4, random_state=SEED).index
    df.loc[return_idx, "total_amount"] *= -1

    # 2. Extreme outlier order amounts (for NumPy z-score / IQR detection)
    outlier_idx = rng.choice(df.index, size=25, replace=False)
    df.loc[outlier_idx, "total_amount"] *= rng.uniform(12, 25, size=25)
    df.loc[outlier_idx, "total_amount"] = df.loc[outlier_idx, "total_amount"].round(2)

    # 3. Mixed date formats (DD/MM/YYYY) in 5% of rows
    bad_date_idx = rng.choice(df.index, size=int(0.05 * n_orders), replace=False)
    df.loc[bad_date_idx, "order_date"] = pd.to_datetime(
        df.loc[bad_date_idx, "order_date"]
    ).dt.strftime("%d/%m/%Y")

    # 4. Duplicate order_ids (100 duplicate rows)
    duplicates = df.sample(n=100, random_state=SEED)
    df = pd.concat([df, duplicates], ignore_index=True)

    return df


if __name__ == "__main__":
    customers_df = generate_customers()
    products_df = generate_products()
    orders_df = generate_orders(customers_df, products_df)

    customers_df.to_csv(os.path.join(RAW_DIR, "customers.csv"), index=False)
    products_df.to_csv(os.path.join(RAW_DIR, "products.csv"), index=False)
    orders_df.to_csv(os.path.join(RAW_DIR, "orders.csv"), index=False)

    print(f"Generated datasets in '{RAW_DIR}':")
    print(f" - customers.csv: {len(customers_df)} rows")
    print(f" - products.csv:  {len(products_df)} rows")
    print(f" - orders.csv:    {len(orders_df)} rows (includes duplicates, mixed dates & outliers)")