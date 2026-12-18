DROP TABLE IF EXISTS customer_rfm_scores;
DROP TABLE IF EXISTS fact_orders;
DROP TABLE IF EXISTS dim_products;
DROP TABLE IF EXISTS dim_customers;

CREATE TABLE dim_customers (
    customer_id      VARCHAR(20) PRIMARY KEY,
    full_name        VARCHAR(100) NOT NULL,
    email            VARCHAR(150) UNIQUE NOT NULL,
    region           VARCHAR(50) DEFAULT 'Unknown',
    signup_date      DATE NOT NULL,
    created_at       TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE dim_products (
    product_id       VARCHAR(20) PRIMARY KEY,
    product_name     VARCHAR(100) NOT NULL,
    category         VARCHAR(50) NOT NULL,
    unit_price       NUMERIC(10, 2) NOT NULL CHECK (unit_price >= 0)
);

CREATE TABLE fact_orders (
    order_id         VARCHAR(25) PRIMARY KEY,
    customer_id      VARCHAR(20) NOT NULL REFERENCES dim_customers(customer_id),
    product_id       VARCHAR(20) NOT NULL REFERENCES dim_products(product_id),
    order_date       DATE NOT NULL,
    quantity         INT NOT NULL CHECK (quantity > 0),
    total_amount     NUMERIC(12, 2) NOT NULL,
    status           VARCHAR(20) NOT NULL,
    is_anomaly       BOOLEAN DEFAULT FALSE,
    loaded_at        TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_fact_orders_customer ON fact_orders(customer_id);
CREATE INDEX idx_fact_orders_date     ON fact_orders(order_date);

CREATE TABLE customer_rfm_scores (
    customer_id       VARCHAR(20) PRIMARY KEY REFERENCES dim_customers(customer_id),
    recency_days      INT NOT NULL,
    frequency_count   INT NOT NULL,
    monetary_value    NUMERIC(12, 2) NOT NULL,
    r_score           SMALLINT CHECK (r_score BETWEEN 1 AND 5),
    f_score           SMALLINT CHECK (f_score BETWEEN 1 AND 5),
    m_score           SMALLINT CHECK (m_score BETWEEN 1 AND 5),
    rfm_segment       VARCHAR(30) NOT NULL,
    is_churned        BOOLEAN NOT NULL,
    calculated_at     TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
