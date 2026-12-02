-- ============================================================================
-- Mercado Brasil — Olist Brazilian E-Commerce Normalization Lab (MySQL 8.0+)
-- Demonstrates UNF -> 1NF -> 2NF -> 3NF -> BCNF step-by-step in MySQL CMD
-- Prerequisite: Run 01_schema.sql and 02_seed_data.sql first (olist_ecommerce)
-- ============================================================================

DROP DATABASE IF EXISTS olist_normalization;
CREATE DATABASE olist_normalization
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE olist_normalization;

-- ============================================================================
-- 1. UNF (Unnormalized Form) — Repeating groups (comma-separated values)
-- ============================================================================
CREATE TABLE norm_unf AS
SELECT
  o.order_id,
  MAX(c.customer_name) AS customer_name,
  MAX(c.customer_city) AS customer_city,
  GROUP_CONCAT(oi.product_id ORDER BY oi.order_item_id SEPARATOR ', ') AS product_ids,
  GROUP_CONCAT(oi.price ORDER BY oi.order_item_id SEPARATOR ', ') AS prices
FROM olist_ecommerce.orders o
JOIN olist_ecommerce.customers c ON o.customer_id = c.customer_id
JOIN olist_ecommerce.order_items oi ON o.order_id = oi.order_id
GROUP BY o.order_id;

SELECT * FROM norm_unf LIMIT 5;

-- ============================================================================
-- 2. 1NF (First Normal Form) — Atomic attributes + Composite Primary Key
-- ============================================================================
CREATE TABLE norm_1nf (
  order_id                      VARCHAR(64) NOT NULL,
  order_item_id                 INT NOT NULL,
  customer_id                   VARCHAR(64) NOT NULL,
  customer_name                 VARCHAR(120),
  customer_zip_code_prefix      VARCHAR(10),
  customer_city                 VARCHAR(100),
  customer_state                CHAR(2),
  order_status                  VARCHAR(32),
  product_id                    VARCHAR(64) NOT NULL,
  product_title                 VARCHAR(200),
  product_category_name         VARCHAR(100),
  product_category_name_english VARCHAR(100),
  seller_id                     VARCHAR(64) NOT NULL,
  seller_name                   VARCHAR(120),
  seller_zip_code_prefix        VARCHAR(10),
  seller_city                   VARCHAR(100),
  seller_state                  CHAR(2),
  price                         DECIMAL(10, 2),
  freight_value                 DECIMAL(10, 2),
  PRIMARY KEY (order_id, order_item_id)
) ENGINE=InnoDB;

INSERT INTO norm_1nf
SELECT
  o.order_id,
  oi.order_item_id,
  c.customer_id,
  c.customer_name,
  c.customer_zip_code_prefix,
  c.customer_city,
  c.customer_state,
  o.order_status,
  p.product_id,
  p.title,
  p.product_category_name,
  pct.product_category_name_english,
  s.seller_id,
  s.seller_name,
  s.seller_zip_code_prefix,
  s.seller_city,
  s.seller_state,
  oi.price,
  oi.freight_value
FROM olist_ecommerce.orders o
JOIN olist_ecommerce.customers c ON o.customer_id = c.customer_id
JOIN olist_ecommerce.order_items oi ON o.order_id = oi.order_id
JOIN olist_ecommerce.products p ON oi.product_id = p.product_id
LEFT JOIN olist_ecommerce.product_category_translation pct
  ON p.product_category_name = pct.product_category_name
JOIN olist_ecommerce.sellers s ON oi.seller_id = s.seller_id;

SELECT COUNT(*) AS total_1nf_rows FROM norm_1nf;

-- ============================================================================
-- 3. 2NF (Second Normal Form) — Remove Partial Dependencies on (order_id, order_item_id)
-- ============================================================================
CREATE TABLE norm_2nf_orders (
  order_id                 VARCHAR(64) PRIMARY KEY,
  customer_id              VARCHAR(64) NOT NULL,
  customer_name            VARCHAR(120),
  customer_zip_code_prefix VARCHAR(10),
  customer_city            VARCHAR(100),
  customer_state           CHAR(2),
  order_status             VARCHAR(32)
) ENGINE=InnoDB;

INSERT INTO norm_2nf_orders
SELECT DISTINCT
  order_id,
  customer_id,
  customer_name,
  customer_zip_code_prefix,
  customer_city,
  customer_state,
  order_status
FROM norm_1nf;

CREATE TABLE norm_2nf_products (
  product_id                    VARCHAR(64) PRIMARY KEY,
  product_title                 VARCHAR(200),
  product_category_name         VARCHAR(100),
  product_category_name_english VARCHAR(100)
) ENGINE=InnoDB;

INSERT INTO norm_2nf_products
SELECT DISTINCT
  product_id,
  product_title,
  product_category_name,
  product_category_name_english
FROM norm_1nf;

CREATE TABLE norm_2nf_sellers (
  seller_id              VARCHAR(64) PRIMARY KEY,
  seller_name            VARCHAR(120),
  seller_zip_code_prefix VARCHAR(10),
  seller_city            VARCHAR(100),
  seller_state           CHAR(2)
) ENGINE=InnoDB;

INSERT INTO norm_2nf_sellers
SELECT DISTINCT
  seller_id,
  seller_name,
  seller_zip_code_prefix,
  seller_city,
  seller_state
FROM norm_1nf;

CREATE TABLE norm_2nf_order_items (
  order_id      VARCHAR(64) NOT NULL,
  order_item_id INT NOT NULL,
  product_id    VARCHAR(64) NOT NULL,
  seller_id     VARCHAR(64) NOT NULL,
  price         DECIMAL(10, 2),
  freight_value DECIMAL(10, 2),
  PRIMARY KEY (order_id, order_item_id),
  FOREIGN KEY (order_id) REFERENCES norm_2nf_orders(order_id),
  FOREIGN KEY (product_id) REFERENCES norm_2nf_products(product_id),
  FOREIGN KEY (seller_id) REFERENCES norm_2nf_sellers(seller_id)
) ENGINE=InnoDB;

INSERT INTO norm_2nf_order_items
SELECT order_id, order_item_id, product_id, seller_id, price, freight_value
FROM norm_1nf;

-- ============================================================================
-- 4. 3NF (Third Normal Form) — Remove Transitive Dependencies
--    (zip -> city, state; customer_id -> customer details; category -> english)
-- ============================================================================
CREATE TABLE norm_3nf_locations (
  zip_code_prefix VARCHAR(10) PRIMARY KEY,
  city            VARCHAR(100),
  state           CHAR(2)
) ENGINE=InnoDB;

INSERT INTO norm_3nf_locations
SELECT zip_code_prefix, MIN(city) AS city, MIN(state) AS state
FROM (
  SELECT customer_zip_code_prefix AS zip_code_prefix, customer_city AS city, customer_state AS state FROM norm_1nf
  UNION
  SELECT seller_zip_code_prefix AS zip_code_prefix, seller_city AS city, seller_state AS state FROM norm_1nf
) AS all_zips
GROUP BY zip_code_prefix;

CREATE TABLE norm_3nf_categories (
  product_category_name         VARCHAR(100) PRIMARY KEY,
  product_category_name_english VARCHAR(100)
) ENGINE=InnoDB;

INSERT INTO norm_3nf_categories
SELECT DISTINCT product_category_name, product_category_name_english
FROM norm_2nf_products
WHERE product_category_name IS NOT NULL;

CREATE TABLE norm_3nf_customers (
  customer_id              VARCHAR(64) PRIMARY KEY,
  customer_name            VARCHAR(120),
  customer_zip_code_prefix VARCHAR(10),
  FOREIGN KEY (customer_zip_code_prefix) REFERENCES norm_3nf_locations(zip_code_prefix)
) ENGINE=InnoDB;

INSERT INTO norm_3nf_customers
SELECT customer_id, MIN(customer_name), MIN(customer_zip_code_prefix)
FROM norm_2nf_orders
GROUP BY customer_id;

CREATE TABLE norm_3nf_sellers (
  seller_id              VARCHAR(64) PRIMARY KEY,
  seller_name            VARCHAR(120),
  seller_zip_code_prefix VARCHAR(10),
  FOREIGN KEY (seller_zip_code_prefix) REFERENCES norm_3nf_locations(zip_code_prefix)
) ENGINE=InnoDB;

INSERT INTO norm_3nf_sellers
SELECT seller_id, seller_name, seller_zip_code_prefix
FROM norm_2nf_sellers;

CREATE TABLE norm_3nf_products (
  product_id            VARCHAR(64) PRIMARY KEY,
  product_title         VARCHAR(200),
  product_category_name VARCHAR(100),
  FOREIGN KEY (product_category_name) REFERENCES norm_3nf_categories(product_category_name)
) ENGINE=InnoDB;

INSERT INTO norm_3nf_products
SELECT product_id, product_title, product_category_name
FROM norm_2nf_products;

CREATE TABLE norm_3nf_orders (
  order_id     VARCHAR(64) PRIMARY KEY,
  customer_id  VARCHAR(64) NOT NULL,
  order_status VARCHAR(32),
  FOREIGN KEY (customer_id) REFERENCES norm_3nf_customers(customer_id)
) ENGINE=InnoDB;

INSERT INTO norm_3nf_orders
SELECT order_id, customer_id, order_status
FROM norm_2nf_orders;

CREATE TABLE norm_3nf_order_items (
  order_id      VARCHAR(64) NOT NULL,
  order_item_id INT NOT NULL,
  product_id    VARCHAR(64) NOT NULL,
  seller_id     VARCHAR(64) NOT NULL,
  price         DECIMAL(10, 2),
  freight_value DECIMAL(10, 2),
  PRIMARY KEY (order_id, order_item_id),
  FOREIGN KEY (order_id) REFERENCES norm_3nf_orders(order_id),
  FOREIGN KEY (product_id) REFERENCES norm_3nf_products(product_id),
  FOREIGN KEY (seller_id) REFERENCES norm_3nf_sellers(seller_id)
) ENGINE=InnoDB;

INSERT INTO norm_3nf_order_items
SELECT order_id, order_item_id, product_id, seller_id, price, freight_value
FROM norm_2nf_order_items;

-- ============================================================================
-- 5. BCNF (Boyce-Codd Normal Form) — Eliminate Non-Superkey Determinants
--    Example: (seller_id, product_category_name) -> fulfillment_hub
--             AND fulfillment_hub -> product_category_name
--    3NF holds (product_category_name is prime), but BCNF is violated because
--    fulfillment_hub is not a superkey. Decompose into two BCNF tables:
-- ============================================================================
CREATE TABLE norm_before_bcnf (
  seller_id             VARCHAR(64) NOT NULL,
  product_category_name VARCHAR(100) NOT NULL,
  fulfillment_hub       VARCHAR(120) NOT NULL,
  PRIMARY KEY (seller_id, product_category_name)
) ENGINE=InnoDB;

INSERT INTO norm_before_bcnf
SELECT DISTINCT
  oi.seller_id,
  p.product_category_name,
  CONCAT('hub_', p.product_category_name) AS fulfillment_hub
FROM olist_ecommerce.order_items oi
JOIN olist_ecommerce.products p ON oi.product_id = p.product_id
WHERE p.product_category_name IS NOT NULL;

CREATE TABLE norm_bcnf_hub_category (
  fulfillment_hub       VARCHAR(120) PRIMARY KEY,
  product_category_name VARCHAR(100) NOT NULL,
  FOREIGN KEY (product_category_name) REFERENCES norm_3nf_categories(product_category_name)
) ENGINE=InnoDB;

INSERT INTO norm_bcnf_hub_category
SELECT DISTINCT fulfillment_hub, product_category_name
FROM norm_before_bcnf;

CREATE TABLE norm_bcnf_seller_hub (
  seller_id       VARCHAR(64) NOT NULL,
  fulfillment_hub VARCHAR(120) NOT NULL,
  PRIMARY KEY (seller_id, fulfillment_hub),
  FOREIGN KEY (seller_id) REFERENCES norm_3nf_sellers(seller_id),
  FOREIGN KEY (fulfillment_hub) REFERENCES norm_bcnf_hub_category(fulfillment_hub)
) ENGINE=InnoDB;

INSERT INTO norm_bcnf_seller_hub
SELECT DISTINCT seller_id, fulfillment_hub
FROM norm_before_bcnf;

-- ============================================================================
-- 6. Verification: Lossless Join Queries (3NF + BCNF)
-- ============================================================================
SHOW TABLES;

SELECT
  o.order_id,
  c.customer_name,
  l.city,
  l.state,
  cat.product_category_name_english,
  p.product_title,
  oi.price
FROM norm_3nf_orders o
JOIN norm_3nf_customers c ON o.customer_id = c.customer_id
JOIN norm_3nf_locations l ON c.customer_zip_code_prefix = l.zip_code_prefix
JOIN norm_3nf_order_items oi ON o.order_id = oi.order_id
JOIN norm_3nf_products p ON oi.product_id = p.product_id
JOIN norm_3nf_categories cat ON p.product_category_name = cat.product_category_name
LIMIT 10;

SELECT
  sh.seller_id,
  s.seller_name,
  hc.product_category_name,
  sh.fulfillment_hub
FROM norm_bcnf_seller_hub sh
JOIN norm_3nf_sellers s ON sh.seller_id = s.seller_id
JOIN norm_bcnf_hub_category hc ON sh.fulfillment_hub = hc.fulfillment_hub
LIMIT 10;
