import gc
from pathlib import Path
import numpy as np
import pandas as pd

# Batas Temporal Split (UTC dalam milidetik Unix)
TRAIN_END_TS = int(pd.Timestamp("2015-08-08 00:00:00+00:00").value // 10**6)
VAL_END_TS = int(pd.Timestamp("2015-08-29 00:00:00+00:00").value // 10**6)


def build_category_features_pandas(category_csv: Path) -> pd.DataFrame:
    cat_df = pd.read_csv(category_csv)
    parent_map = dict(zip(cat_df["categoryid"], cat_df["parentid"]))

    def get_root_and_depth(cid):
        depth = 0
        curr = cid
        visited = set()
        while pd.notna(parent_map.get(curr)) and curr not in visited:
            visited.add(curr)
            curr = int(parent_map[curr])
            depth += 1
        return int(curr), depth

    roots, depths = zip(*[get_root_and_depth(c) for c in cat_df["categoryid"]])
    cat_df["parentid"] = cat_df["parentid"].astype("Int64")
    cat_df["root_categoryid"] = pd.Series(roots, dtype="int64")
    cat_df["category_depth"] = pd.Series(depths, dtype="int32")
    return cat_df.sort_values("categoryid").reset_index(drop=True)


def aggregate_interactions_pandas(df: pd.DataFrame) -> pd.DataFrame:
    agg = (
        df.assign(
            view_count=(df["event"] == "view").astype("int32"),
            addtocart_count=(df["event"] == "addtocart").astype("int32"),
            transaction_count=(df["event"] == "transaction").astype("int32"),
        )
        .groupby(["visitorid", "itemid"], as_index=False)
        .agg(
            view_count=("view_count", "sum"),
            addtocart_count=("addtocart_count", "sum"),
            transaction_count=("transaction_count", "sum"),
            first_timestamp=("timestamp", "min"),
            last_timestamp=("timestamp", "max"),
        )
    )
    agg["total_events"] = (
        agg["view_count"] + agg["addtocart_count"] + agg["transaction_count"]
    )
    return agg.sort_values(["visitorid", "itemid"]).reset_index(drop=True)


def build_item_features_pandas(
    prop_files: list[Path],
    cat_features: pd.DataFrame,
    cutoff_ts: int = TRAIN_END_TS,
    chunksize: int = 1_000_000,
) -> pd.DataFrame:
    """Ambil snapshot terbaru (timestamp < cutoff_ts) untuk categoryid & available."""
    latest_cat = {}
    latest_avail = {}

    for path in prop_files:
        for chunk in pd.read_csv(path, chunksize=chunksize):
            # Filter ketat anti-leakage + properti target
            sub = chunk[
                (chunk["timestamp"] < cutoff_ts)
                & (chunk["property"].isin(["categoryid", "available"]))
            ]
            if sub.empty:
                continue

            for prop_name, store in [("categoryid", latest_cat), ("available", latest_avail)]:
                p_df = sub[sub["property"] == prop_name]
                if p_df.empty:
                    continue
                # Ambil baris dengan timestamp maksimum per itemid di dalam chunk
                idx = p_df.groupby("itemid")["timestamp"].idxmax()
                best = p_df.loc[idx, ["itemid", "timestamp", "value"]]
                for row in best.itertuples(index=False):
                    prev = store.get(row.itemid)
                    if prev is None or row.timestamp > prev[0]:
                        store[row.itemid] = (int(row.timestamp), row.value)

    cat_df = pd.DataFrame(
        [(k, v[1]) for k, v in latest_cat.items()], columns=["itemid", "categoryid"]
    )
    cat_df["categoryid"] = pd.to_numeric(cat_df["categoryid"], errors="coerce").astype("Int64")

    avail_df = pd.DataFrame(
        [(k, v[1]) for k, v in latest_avail.items()], columns=["itemid", "available"]
    )
    avail_df["available"] = pd.to_numeric(avail_df["available"], errors="coerce").astype("Int8")

    item_features = pd.merge(cat_df, avail_df, on="itemid", how="outer")
    item_features = item_features.merge(
        cat_features[["categoryid", "parentid", "root_categoryid", "category_depth"]],
        on="categoryid",
        how="left",
    )
    return item_features.sort_values("itemid").reset_index(drop=True)


def run_pandas_pipeline(raw_dir: Path, out_dir: Path, sample_frac: float = 1.0) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)

    # 1. Baca & bersihkan events
    events = pd.read_csv(raw_dir / "events.csv")
    if sample_frac < 1.0:
        # Sampling deterministik berdasarkan urutan waktu
        events = events.sort_values(["timestamp", "visitorid", "itemid"]).reset_index(drop=True)
        n_keep = int(len(events) * sample_frac)
        events = events.iloc[:n_keep].copy()

    events = events.drop_duplicates().copy()
    events["event_dt"] = pd.to_datetime(events["timestamp"], unit="ms", utc=True)

    # 2. Temporal split
    train_ev = events[events["timestamp"] < TRAIN_END_TS]
    val_ev = events[(events["timestamp"] >= TRAIN_END_TS) & (events["timestamp"] < VAL_END_TS)]
    test_ev = events[events["timestamp"] >= VAL_END_TS]

    # 3. Agregasi user-item (keseluruhan & per split)
    all_inter = aggregate_interactions_pandas(events)
    train_inter = aggregate_interactions_pandas(train_ev)
    val_inter = aggregate_interactions_pandas(val_ev)
    test_inter = aggregate_interactions_pandas(test_ev)

    # 4. Fitur kategori & item (point-in-time snapshot < TRAIN_END_TS)
    cat_features = build_category_features_pandas(raw_dir / "category_tree.csv")
    item_features = build_item_features_pandas(
        [raw_dir / "item_properties_part1.csv", raw_dir / "item_properties_part2.csv"],
        cat_features=cat_features,
        cutoff_ts=TRAIN_END_TS,
    )

    # 5. Ekspor 7 file Parquet
    events.to_parquet(out_dir / "cleaned_events.parquet", index=False)
    all_inter.to_parquet(out_dir / "user_item_interactions.parquet", index=False)
    train_inter.to_parquet(out_dir / "train_interactions.parquet", index=False)
    val_inter.to_parquet(out_dir / "validation_interactions.parquet", index=False)
    test_inter.to_parquet(out_dir / "test_interactions.parquet", index=False)
    cat_features.to_parquet(out_dir / "category_features.parquet", index=False)
    item_features.to_parquet(out_dir / "item_features.parquet", index=False)

    stats = {
        "cleaned_events_rows": len(events),
        "all_interactions_rows": len(all_inter),
        "train_interactions_rows": len(train_inter),
        "val_interactions_rows": len(val_inter),
        "test_interactions_rows": len(test_inter),
        "category_features_rows": len(cat_features),
        "item_features_rows": len(item_features),
    }

    del events, train_ev, val_ev, test_ev, all_inter, train_inter, val_inter, test_inter
    gc.collect()
    return stats
