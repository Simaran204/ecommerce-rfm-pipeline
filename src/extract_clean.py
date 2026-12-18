import os
import numpy as np
import pandas as pd

RAW_DIR = os.path.join("data", "raw")
PROCESSED_DIR = os.path.join("data", "processed")
os.makedirs(PROCESSED_DIR, exist_ok=True)


def clean_customers() -> pd.DataFrame:
    df = pd.read_csv(os.path.join(RAW_DIR, "customers.csv"))
    df["region"] = df["region"].fillna("Unknown").str.strip()
    df["email"] = df["email"].str.strip().str.lower()
    df["signup_date"] = pd.to_datetime(df["signup_date"], format="mixed").dt.strftime("%Y-%m-%d")
    df = df.drop_duplicates(subset=["customer_id"]).reset_index(drop=True)
    return df


def clean_products() -> pd.DataFrame:
    df = pd.read_csv(os.path.join(RAW_DIR, "products.csv"))
    df["category"] = df["category"].str.strip()
    df["unit_price"] = pd.to_numeric(df["unit_price"], errors="coerce")
    df = df.dropna(subset=["product_id", "unit_price"])
    df = df[df["unit_price"] >= 0]
    df = df.drop_duplicates(subset=["product_id"]).reset_index(drop=True)
    return df


def clean_orders() -> tuple[pd.DataFrame, pd.DataFrame]:
    df = pd.read_csv(os.path.join(RAW_DIR, "orders.csv"))
    raw_count = len(df)

    # 1. Remove duplicate order_ids
    df = df.drop_duplicates(subset=["order_id"], keep="first").copy()
    dedup_removed = raw_count - len(df)

    # 2. Parse mixed date formats (YYYY-MM-DD and DD/MM/YYYY)
    df["order_date"] = pd.to_datetime(df["order_date"], format="mixed", dayfirst=True, errors="coerce")

    # 3. Quarantine invalid rows (missing IDs, unparseable dates, non-positive quantity)
    invalid_mask = (
        df["order_id"].isna()
        | df["customer_id"].isna()
        | df["product_id"].isna()
        | df["order_date"].isna()
        | (df["quantity"] <= 0)
    )
    quarantined_df = df[invalid_mask].copy()
    clean_df = df[~invalid_mask].copy()

    # Format date as ISO string for PostgreSQL
    clean_df["order_date"] = clean_df["order_date"].dt.strftime("%Y-%m-%d")

    # 4. Flag extreme order-value outliers using NumPy Z-score (|z| > 3)
    positive_amounts = clean_df.loc[clean_df["total_amount"] > 0, "total_amount"].to_numpy()
    mean_val = np.mean(positive_amounts)
    std_val = np.std(positive_amounts)

    all_amounts = clean_df["total_amount"].to_numpy()
    z_scores = np.abs((all_amounts - mean_val) / std_val)
    clean_df["is_anomaly"] = z_scores > 3

    print(f"Orders cleaning summary:")
    print(f" - Raw rows:            {raw_count}")
    print(f" - Duplicates dropped:  {dedup_removed}")
    print(f" - Quarantined rows:    {len(quarantined_df)}")
    print(f" - Anomalies flagged:   {int(clean_df['is_anomaly'].sum())}")
    print(f" - Clean rows ready:    {len(clean_df)}")

    return clean_df.reset_index(drop=True), quarantined_df.reset_index(drop=True)


if __name__ == "__main__":
    customers_clean = clean_customers()
    products_clean = clean_products()
    orders_clean, orders_quarantined = clean_orders()

    customers_clean.to_csv(os.path.join(PROCESSED_DIR, "customers_clean.csv"), index=False)
    products_clean.to_csv(os.path.join(PROCESSED_DIR, "products_clean.csv"), index=False)
    orders_clean.to_csv(os.path.join(PROCESSED_DIR, "orders_clean.csv"), index=False)
    orders_quarantined.to_csv(os.path.join(PROCESSED_DIR, "quarantined_orders.csv"), index=False)

    print(f"\nSaved cleaned files to '{PROCESSED_DIR}'.")