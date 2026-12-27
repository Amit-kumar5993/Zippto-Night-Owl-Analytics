"""Deep edge-case verification for Zippto Night Owl cleaning & definitions."""
from pathlib import Path
import pandas as pd
import numpy as np

RAW = Path("data/raw")
orders = pd.read_csv(RAW / "orders.csv", dtype={"order_id": str, "customer_id": str, "store_id": str, "rider_id": str, "city": str, "created_at": str, "source_system": str, "status": str, "promo_code": str})
stores = pd.read_csv(RAW / "stores.csv")
exp = pd.read_csv(RAW / "experiment_assignment.csv")

# 1. Exact source_system vs ends_Z check
has_z = orders["created_at"].str.endswith("Z", na=False)
print("=== source_system vs ends_Z ===")
print(pd.crosstab(orders["source_system"], has_z, margins=True))
print("Exact has_T vs has_Z:")
print(pd.crosstab(orders["created_at"].str.contains("T"), has_z, margins=True))

# 2. Convert to IST
ts_ist = pd.Series(index=orders.index, dtype="datetime64[ns]")
ts_ist[has_z] = pd.to_datetime(orders.loc[has_z, "created_at"], utc=True).dt.tz_convert("Asia/Kolkata").dt.tz_localize(None)
ts_ist[~has_z] = pd.to_datetime(orders.loc[~has_z, "created_at"])
orders["ts_ist"] = ts_ist
orders["city_raw"] = orders["city"]

city_map = {
    "bengaluru": "Bengaluru", "bangalore": "Bengaluru", "blr": "Bengaluru",
    "mumbai": "Mumbai", "bombay": "Mumbai", "mum": "Mumbai",
    "gurugram": "Gurugram", "gurgaon": "Gurugram", "ggn": "Gurugram",
    "hyderabad": "Hyderabad", "hyd": "Hyderabad",
}
orders["city_clean"] = orders["city"].str.strip().str.lower().map(city_map)

# 3. Check duplicate order_ids AFTER IST conversion & city normalization
dup_mask = orders["order_id"].duplicated(keep=False)
dups = orders[dup_mask].sort_values("order_id")
check_cols = ["customer_id", "store_id", "rider_id", "city_clean", "ts_ist", "status", "gmv", "discount", "delivery_fee", "promo_code", "promised_minutes", "delivered_minutes", "is_test"]
diff_after = dups.groupby("order_id")[check_cols].nunique(dropna=False)
print("\n=== DUPLICATES AFTER IST + CITY NORMALIZATION ===")
print("Any column differing after IST + city norm?", (diff_after > 1).any().to_dict())
if (diff_after > 1).any().any():
    bad_ids = diff_after[(diff_after > 1).any(axis=1)].index[:5]
    print(dups[dups["order_id"].isin(bad_ids)].to_string())

# 4. Exact waterfall counts (order matters: document clearly!)
print("\n=== M1 WATERFALL CHECK ===")
print("1. Raw rows:", len(orders))
n_utc_raw = has_z.sum()
print("   - Raw rows stamped UTC (Z / legacy_pos):", n_utc_raw)
n_city_messy = (orders["city_raw"] != orders["city_clean"]).sum()
print("   - Raw rows with non-canonical city spelling/whitespace:", n_city_messy)
n_test_raw = (orders["is_test"] == True).sum()
print("   - Raw rows with is_test=True:", n_test_raw)

# Order A: dedup on order_id FIRST, then remove test
dedup = orders.drop_duplicates(subset=["order_id"], keep="first").copy()
print("After dedup on order_id:", len(dedup), f"(removed {len(orders) - len(dedup)} dup rows)")
print("   Dup rows breakdown by status:", orders.loc[orders["order_id"].duplicated(keep="first"), "status"].value_counts().to_dict())
print("   Dup rows breakdown by is_test:", orders.loc[orders["order_id"].duplicated(keep="first"), "is_test"].value_counts().to_dict())
print("   Dup rows UTC count:", has_z[orders["order_id"].duplicated(keep="first")].sum())

no_test = dedup[dedup["is_test"] == False].copy()
print("After removing test orders:", len(no_test), f"(removed {len(dedup) - len(no_test)} test rows)")
print("   Test breakdown by status:", dedup.loc[dedup["is_test"] == True, "status"].value_counts().to_dict())

print("Status counts in dedup+no_test:", no_test["status"].value_counts().to_dict())

# Also check if we remove test FIRST, then dedup
nt_first = orders[orders["is_test"] == False]
print("   [Order B: test first] removed test:", len(orders) - len(nt_first), "then removed dup:", nt_first["order_id"].duplicated(keep="first").sum())

# 5. Date ranges by status (cleaned non-test dedup)
print("\n=== DATE RANGES (IST) BY STATUS ===")
for st, g in no_test.groupby("status"):
    print(f"  {st}: min={g['ts_ist'].min()}, max={g['ts_ist'].max()}, n={len(g)}")

deliv = no_test[no_test["status"] == "DELIVERED"].copy()
ref = no_test[no_test["status"] == "REFUNDED"].copy()
ref["base_order_id"] = ref["order_id"].str.replace(r"-R$", "", regex=True)

print("\n=== CHECK DELIVERED HOURS (IST) ===")
deliv["hour"] = deliv["ts_ist"].dt.hour
deliv["is_night"] = deliv["hour"] < 4
deliv["since_launch"] = deliv["ts_ist"] >= "2026-09-28 00:00:00"
deliv["date"] = deliv["ts_ist"].dt.date
print("Hours for DELIVERED pre-launch:", sorted(deliv.loc[~deliv["since_launch"], "hour"].unique()))
print("Hours for DELIVERED post-launch:", sorted(deliv.loc[deliv["since_launch"], "hour"].unique()))
print("Min/max date pre-launch:", deliv.loc[~deliv["since_launch"], "date"].min(), "to", deliv.loc[~deliv["since_launch"], "date"].max(), "n_days:", deliv.loc[~deliv["since_launch"], "date"].nunique())
print("Min/max date post-launch:", deliv.loc[deliv["since_launch"], "date"].min(), "to", deliv.loc[deliv["since_launch"], "date"].max(), "n_days:", deliv.loc[deliv["since_launch"], "date"].nunique())

# Check Monday 2026-11-23 if any
print("Orders on 2026-11-23:", (deliv["ts_ist"] >= "2026-11-23").sum())

# Check hour 4-5 in DELIVERED vs CANCELLED vs REFUNDED
print("\n=== HOURS 0..6 BY STATUS ===")
no_test["hour"] = no_test["ts_ist"].dt.hour
print(pd.crosstab(no_test["hour"], no_test["status"]).loc[0:7])

# 6. Check raw unadjusted UTC hour misclassification (huge M1 & M7 insight!)
deliv_post = deliv[deliv["since_launch"]].copy()
raw_hour = pd.to_datetime(deliv_post["created_at"].str.replace("Z", "", regex=False), format="mixed").dt.hour
deliv_post["raw_hour"] = raw_hour
deliv_post["raw_is_night"] = raw_hour < 4
print("\n=== UTC MISCLASSIFICATION IMPACT (CLEANED DELIVERED SINCE LAUNCH) ===")
print(pd.crosstab(deliv_post["raw_is_night"], deliv_post["is_night"], margins=True))
# Also check launch cutoff misclassification!
raw_dt = pd.to_datetime(deliv["created_at"].str.replace("Z", "", regex=False), format="mixed")
print("Orders crossing 2026-09-28 launch boundary due to UTC vs IST:", ((raw_dt >= "2026-09-28") != (deliv["ts_ist"] >= "2026-09-28")).sum())

# 7. Store-night coverage (including 0-order store-nights!)
night_stores = stores[stores["night_enabled"] == True]["store_id"].tolist()
night_dates = sorted(deliv_post["date"].unique())
print("\n=== STORE-NIGHT COVERAGE (SINCE LAUNCH) ===")
print("Night-enabled stores:", len(night_stores), "Days since launch:", len(night_dates), "Total store-nights:", len(night_stores) * len(night_dates))
night_orders = deliv_post[deliv_post["is_night"]]
active_sn = night_orders.groupby(["store_id", "date"]).size().reset_index(name="n_orders")
print("Active store-nights (with >=1 delivered night order):", len(active_sn))
print("Zero-order store-nights:", len(night_stores) * len(night_dates) - len(active_sn))
print("Orders per active store-night quantiles:", active_sn["n_orders"].quantile([0, 0.05, 0.25, 0.5, 0.75, 0.95, 1.0]).to_dict())
by_city_sn = night_orders.groupby("city_clean").apply(
    lambda g: pd.Series({
        "active_sn": g.groupby(["store_id", "date"]).ngroups,
        "total_sn": 4 * len(night_dates),
        "zero_sn": 4 * len(night_dates) - g.groupby(["store_id", "date"]).ngroups,
        "night_orders": len(g),
    }), include_groups=False
)
print(by_city_sn)

# 8. Check discount > gmv rows
disc_gt = deliv[deliv["discount"] > deliv["gmv"]]
print("\n=== DISCOUNT > GMV ROWS ===")
print("Count:", len(disc_gt), "since launch:", (disc_gt["ts_ist"] >= "2026-09-28").sum(), "night:", (disc_gt["is_night"]).sum())
print(disc_gt[["order_id", "city_clean", "ts_ist", "gmv", "discount", "delivery_fee", "promo_code"]].head(10).to_string())

# 9. Check promo_code & delivery_fee vs experiment_group
deliv_post_e = deliv_post.merge(exp, on="customer_id", how="left")
print("\n=== DELIVERY FEE BY NIGHT/DAY & EXPERIMENT GROUP (SINCE LAUNCH) ===")
print(pd.crosstab([deliv_post_e["is_night"], deliv_post_e["experiment_group"]], deliv_post_e["delivery_fee"], margins=True))
print("\n=== PROMO CODE BY NIGHT/DAY & EXPERIMENT GROUP (SINCE LAUNCH) ===")
print(pd.crosstab([deliv_post_e["is_night"], deliv_post_e["experiment_group"]], deliv_post_e["promo_code"].fillna("NONE"), margins=True))

# 10. Check refund lag & base_order matching
print("\n=== REFUND LINKAGE CHECK (DEDUP, NON-TEST) ===")
print("Total clean refunds:", len(ref))
print("Matched to DELIVERED base order:", ref["base_order_id"].isin(deliv["order_id"]).sum())
print("Matched to CANCELLED base order:", ref["base_order_id"].isin(no_test.loc[no_test["status"] == "CANCELLED", "order_id"]).sum())
ref_m = ref.merge(deliv[["order_id", "ts_ist", "gmv"]].rename(columns={"order_id": "base_order_id", "ts_ist": "base_ts_ist", "gmv": "base_gmv"}), on="base_order_id", how="left")
lag_hrs = (ref_m["ts_ist"] - ref_m["base_ts_ist"]).dt.total_seconds() / 3600.0
print("Refund lag (hours) describe:", lag_hrs.describe().to_dict())
print("Refunds where base is night vs refund_ts is night:")
print(pd.crosstab(ref_m["base_ts_ist"].dt.hour < 4, ref_m["ts_ist"].dt.hour < 4, margins=True))
print("Refunds where base >= Sep 28 vs refund_ts >= Sep 28:")
print(pd.crosstab(ref_m["base_ts_ist"] >= "2026-09-28", ref_m["ts_ist"] >= "2026-09-28", margins=True))
