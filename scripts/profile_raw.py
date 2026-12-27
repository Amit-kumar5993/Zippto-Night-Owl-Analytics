"""Deep profile of all raw Zippto Night Owl files before making any cleaning assumptions."""
import json
from pathlib import Path
import pandas as pd
import numpy as np

RAW = Path("data/raw")
orders = pd.read_csv(RAW / "orders.csv", dtype={"order_id": str, "customer_id": str, "store_id": str, "rider_id": str, "city": str, "created_at": str, "source_system": str, "status": str, "promo_code": str})
customers = pd.read_csv(RAW / "customers.csv")
stores = pd.read_csv(RAW / "stores.csv")
riders = pd.read_csv(RAW / "riders.csv")
exp = pd.read_csv(RAW / "experiment_assignment.csv")
cost_rider = pd.read_csv(RAW / "cost_rider_by_hour.csv")
cost_sheet = json.loads((RAW / "cost_sheet.json").read_text())

print("=== SHAPES ===")
for name, df in [("orders", orders), ("customers", customers), ("stores", stores), ("riders", riders), ("exp", exp)]:
    print(f"{name}: {df.shape}, exact_dups={df.duplicated().sum()}")

print("\n=== ORDERS DTYPES & NULLS ===")
print(orders.isna().sum())

print("\n=== STATUS VALUES ===")
print(orders["status"].value_counts(dropna=False))

print("\n=== SOURCE_SYSTEM VALUES ===")
print(orders["source_system"].value_counts(dropna=False))

print("\n=== IS_TEST VALUES ===")
print(orders["is_test"].value_counts(dropna=False))

print("\n=== CITY RAW VALUES (repr to catch whitespace) ===")
for val, cnt in orders["city"].value_counts(dropna=False).items():
    print(f"  {repr(val)}: {cnt}")

print("\n=== PROMO_CODE VALUES ===")
print(orders["promo_code"].value_counts(dropna=False))

print("\n=== DUPLICATE ORDER_ID ANALYSIS ===")
print("Total rows:", len(orders))
print("Unique order_id:", orders["order_id"].nunique())
print("Duplicate order_id rows (keep='first'):", orders["order_id"].duplicated(keep="first").sum())
print("Exact full-row duplicates (keep='first'):", orders.duplicated(keep="first").sum())
dup_ids = orders[orders["order_id"].duplicated(keep=False)].sort_values("order_id")
print("Rows sharing an order_id:", len(dup_ids))
if len(dup_ids) > 0:
    print("Duplicate order_id status breakdown:")
    print(dup_ids["status"].value_counts(dropna=False))
    print("Duplicate order_id is_test breakdown:")
    print(dup_ids["is_test"].value_counts(dropna=False))
    print("Duplicate order_id source_system breakdown:")
    print(dup_ids["source_system"].value_counts(dropna=False))
    # Check if duplicated order_ids ever differ in any column
    diff_cols = dup_ids.groupby("order_id").nunique(dropna=False)
    any_diff = (diff_cols > 1).any(axis=0)
    print("Columns differing within duplicate order_id:")
    print(any_diff[any_diff])
    sample_diff_ids = diff_cols[(diff_cols > 1).any(axis=1)].index[:5]
    if len(sample_diff_ids) > 0:
        print("Sample differing duplicate order_ids:")
        print(dup_ids[dup_ids["order_id"].isin(sample_diff_ids)].to_string())

print("\n=== TEST ORDER OVERLAP ===")
print(pd.crosstab(orders["is_test"], orders["status"], margins=True))
test_df = orders[orders["is_test"] == True]
print("Test exact dups:", test_df.duplicated(keep="first").sum())
print("Test dup order_ids:", test_df["order_id"].duplicated(keep="first").sum())

print("\n=== TIMESTAMP FORMATS & SOURCE_SYSTEM ===")
has_t = orders["created_at"].str.contains("T", na=False)
has_z = orders["created_at"].str.endswith("Z", na=False)
has_plus = orders["created_at"].str.contains(r"\+", na=False)
print(pd.crosstab([orders["source_system"], has_z], [has_t, has_plus], margins=True))
print("Sample created_at by source_system & has_z:")
for (ss, hz), grp in orders.groupby(["source_system", has_z]):
    print(f"  ({ss}, ends_Z={hz}): count={len(grp)}, samples={grp['created_at'].head(3).tolist()}")

print("\n=== CHECK IF DUPLICATES DIFFER BY TIMESTAMP OR CITY ===")
if len(dup_ids) > 0:
    print("First 10 duplicate rows:")
    print(dup_ids.head(10).to_string())

print("\n=== REFUND ROWS ANALYSIS ===")
ref = orders[orders["status"] == "REFUNDED"].copy()
print("Refund rows total:", len(ref))
print("Refund order_id ends with -R:", ref["order_id"].str.endswith("-R").sum())
print("Refund is_test:", ref["is_test"].value_counts(dropna=False).to_dict())
print("Refund exact dups:", ref.duplicated(keep="first").sum())
print("Refund dup order_id:", ref["order_id"].duplicated(keep="first").sum())
print("Refund base order_id check:")
ref["base_order_id"] = ref["order_id"].str.replace(r"-R$", "", regex=True)
all_ids = set(orders[orders["status"] != "REFUNDED"]["order_id"])
print("  Unique refund base_order_ids:", ref["base_order_id"].nunique())
print("  Refund base_order_ids matching non-refund order:", ref["base_order_id"].isin(all_ids).sum())
print("  Refund base_order_ids duplicated:", ref["base_order_id"].duplicated().sum())
non_ref_status = orders[orders["order_id"].isin(ref["base_order_id"])]["status"].value_counts()
print("  Status of base orders referenced by refunds:", non_ref_status.to_dict())
print("  Refund gmv summary:", ref["gmv"].describe().to_dict())
print("  Refund discount != 0:", (ref["discount"] != 0).sum())
print("  Refund delivery_fee != 0:", (ref["delivery_fee"] != 0).sum())
print("  Refund has_z:", ref["created_at"].str.endswith("Z", na=False).value_counts().to_dict())

# Check if any non-REFUNDED row has negative gmv
neg_non_ref = orders[(orders["status"] != "REFUNDED") & (orders["gmv"] <= 0)]
print("  Non-REFUNDED rows with gmv <= 0:", len(neg_non_ref))

# Check if refund magnitude equals base order gmv
base_orders = orders[orders["status"] == "DELIVERED"].drop_duplicates(subset=["order_id"]).set_index("order_id")
ref_dedup = ref.drop_duplicates(subset=["order_id"]).copy()
ref_dedup["base_gmv"] = ref_dedup["base_order_id"].map(base_orders["gmv"])
ref_dedup["base_created_at"] = ref_dedup["base_order_id"].map(base_orders["created_at"])
ref_dedup["base_is_test"] = ref_dedup["base_order_id"].map(base_orders["is_test"])
ref_dedup["gmv_diff"] = ref_dedup["gmv"] + ref_dedup["base_gmv"]
print("  Refund rows whose base order is_test=True:", ref_dedup["base_is_test"].value_counts(dropna=False).to_dict())
print("  Refund abs(gmv) == base_gmv (within 0.01):", (ref_dedup["gmv_diff"].abs() <= 0.01).value_counts(dropna=False).to_dict())
print("  Refund partial (|refund| < base_gmv):", ((-ref_dedup["gmv"]) < ref_dedup["base_gmv"] - 0.01).sum())
print("  Refund > base_gmv:", ((-ref_dedup["gmv"]) > ref_dedup["base_gmv"] + 0.01).sum())
print("  Refund timestamps vs base order timestamps (same string?):", (ref_dedup["created_at"] == ref_dedup["base_created_at"]).value_counts(dropna=False).to_dict())

print("\n=== NUMERIC RANGES ON DELIVERED ORDERS ===")
deliv = orders[orders["status"] == "DELIVERED"]
print(deliv[["gmv", "discount", "delivery_fee", "promised_minutes", "delivered_minutes"]].describe().to_string())
print("Negative discount:", (deliv["discount"] < 0).sum())
print("Discount > GMV:", (deliv["discount"] > deliv["gmv"]).sum())
print("Negative delivery_fee:", (deliv["delivery_fee"] < 0).sum())
print("Negative delivered_minutes:", (deliv["delivered_minutes"] < 0).sum())
print("Null delivered_minutes:", deliv["delivered_minutes"].isna().sum())
print("Promised_minutes values:", deliv["promised_minutes"].value_counts(dropna=False).to_dict())
print("Delivery_fee values:", deliv["delivery_fee"].value_counts(dropna=False).to_dict())

print("\n=== CANCELLED / OTHER STATUSES ===")
for st in orders["status"].unique():
    if st not in ("DELIVERED", "REFUNDED"):
        sub = orders[orders["status"] == st]
        print(f"Status={st}: n={len(sub)}, is_test={sub['is_test'].value_counts().to_dict()}, dups={sub['order_id'].duplicated().sum()}")

print("\n=== FOREIGN KEY INTEGRITY ===")
print("Customers unique:", customers["customer_id"].nunique(), "vs rows:", len(customers))
print("Customers city values:", customers["city"].value_counts(dropna=False).to_dict())
print("Customers signup_date min/max:", customers["signup_date"].min(), customers["signup_date"].max())
print("Orders customer_id not in customers:", (~orders["customer_id"].isin(customers["customer_id"])).sum())
print("Orders store_id not in stores:", (~orders["store_id"].isin(stores["store_id"])).sum())
print("Orders rider_id not in riders:", (~orders["rider_id"].isin(riders["rider_id"])).sum())
print("Orders customer_id not in exp:", (~orders["customer_id"].isin(exp["customer_id"])).sum())
print("Exp unique customer_id:", exp["customer_id"].nunique(), "vs rows:", len(exp))
print("Exp groups:", exp["experiment_group"].value_counts(dropna=False).to_dict())
print("Exp assigned_at:", exp["assigned_at"].value_counts(dropna=False).to_dict())

# Check if raw order city ever disagrees with store city or customer city
orders_s = orders.merge(stores[["store_id", "city"]].rename(columns={"city": "store_city"}), on="store_id", how="left")
orders_s = orders_s.merge(customers[["customer_id", "city"]].rename(columns={"city": "cust_city"}), on="customer_id", how="left")
city_map = {
    "bengaluru": "Bengaluru", "bangalore": "Bengaluru", "blr": "Bengaluru",
    "mumbai": "Mumbai", "bombay": "Mumbai", "mum": "Mumbai",
    "gurugram": "Gurugram", "gurgaon": "Gurugram", "ggn": "Gurugram",
    "hyderabad": "Hyderabad", "hyd": "Hyderabad",
}
norm = orders_s["city"].fillna("").str.strip().str.lower().map(city_map)
print("\n=== CITY NORMALIZATION CHECK ===")
print("Unmapped raw cities:", orders_s.loc[norm.isna(), "city"].value_counts(dropna=False).to_dict())
print("Normalized city != store_city:", (norm != orders_s["store_city"]).sum())
print("Normalized city != cust_city:", (norm != orders_s["cust_city"]).sum())
if (norm != orders_s["store_city"]).sum() > 0:
    print(orders_s.loc[norm != orders_s["store_city"], ["order_id", "city", "store_id", "store_city", "cust_city"]].head(10).to_string())

print("\n=== TIMESTAMP CONVERSION TO IST CHECK ===")
raw_ts = orders["created_at"].copy()
is_utc = raw_ts.str.endswith("Z", na=False)
ts_utc = pd.to_datetime(raw_ts[is_utc], utc=True).dt.tz_convert("Asia/Kolkata").dt.tz_localize(None)
ts_ist = pd.to_datetime(raw_ts[~is_utc])
ts_all = pd.Series(index=orders.index, dtype="datetime64[ns]")
ts_all[is_utc] = ts_utc
ts_all[~is_utc] = ts_ist
print("IST min:", ts_all.min(), "IST max:", ts_all.max())
print("Hours (raw unadjusted string hour) distribution for legacy_pos UTC rows:")
print(pd.to_datetime(raw_ts[is_utc].str.rstrip("Z")).dt.hour.value_counts().sort_index().to_dict())
print("Hours (converted IST) distribution for legacy_pos UTC rows:")
print(ts_utc.dt.hour.value_counts().sort_index().to_dict())
print("Hours (IST) distribution for app rows:")
print(ts_ist.dt.hour.value_counts().sort_index().to_dict())
print("Check night orders on night_enabled=False stores (after IST conversion):")
orders_s["ts_ist"] = ts_all
orders_s = orders_s.merge(stores[["store_id", "night_enabled"]], on="store_id", how="left")
orders_s["is_night"] = orders_s["ts_ist"].dt.hour < 4
print(pd.crosstab([orders_s["status"], orders_s["is_night"]], orders_s["night_enabled"], margins=True))
print("Check night orders BEFORE launch (2026-09-28 00:00 IST):")
print(pd.crosstab([orders_s["ts_ist"] >= "2026-09-28", orders_s["is_night"]], orders_s["status"], margins=True))
