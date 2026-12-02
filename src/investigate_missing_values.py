
import pandas as pd
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_DIR / "data" / "processed"

# Load datasets
orders = pd.read_csv(DATA_DIR / "orders_cleaned.csv")
products = pd.read_csv(DATA_DIR / "products_cleaned.csv")
reviews = pd.read_csv(DATA_DIR / "reviews_cleaned.csv")

print("=" * 65)
print("       INVESTIGATION OF MISSING VALUES")
print("=" * 65)

# 1. Investigate missing order dates by status
print("\n1. MISSING ORDER DATES BY ORDER STATUS")

date_columns = [
    "order_approved_at",
    "order_delivered_carrier_date",
    "order_delivered_customer_date"
]

for column in date_columns:
    print(f"\nMissing {column}:")
    print(
        orders.groupby("order_status")[column]
        .apply(lambda x: x.isnull().sum())
    )

# 2. Investigate missing product information
print("\n\n2. MISSING PRODUCT INFORMATION")

product_columns = [
    "product_name_lenght",
    "product_description_lenght",
    "product_photos_qty",
    "product_weight_g",
    "product_length_cm",
    "product_height_cm",
    "product_width_cm"
]

print(products[product_columns].isnull().sum())

print(
    "\nProducts with missing information:",
    products[product_columns].isnull().any(axis=1).sum()
)

# 3. Investigate missing review comments
print("\n\n3. REVIEW COMMENT INVESTIGATION")

print("Total reviews:", len(reviews))

print(
    "Missing review titles:",
    reviews["review_comment_title"].isnull().sum()
)

print(
    "Missing review messages:",
    reviews["review_comment_message"].isnull().sum()
)

print(
    "Missing both title and message:",
    (
        reviews["review_comment_title"].isnull()
        & reviews["review_comment_message"].isnull()
    ).sum()
)

print("\nReview scores:")
print(reviews["review_score"].value_counts().sort_index())

print("\n" + "=" * 65)
print("       INVESTIGATION COMPLETED")
print("=" * 65)
