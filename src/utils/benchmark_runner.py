import gc
import os
import shutil
import threading
import time
from pathlib import Path

import pandas as pd
import psutil
from pyspark.sql import SparkSession, Window
from pyspark.sql import functions as F
from pyspark.sql.types import DoubleType, LongType, StringType, StructField, StructType

TRAIN_END_TS = int(pd.Timestamp("2015-08-08 00:00:00+00:00").value // 10**6)

EVENTS_SCHEMA = StructType([
    StructField("timestamp", LongType(), True),
    StructField("visitorid", LongType(), True),
    StructField("event", StringType(), True),
    StructField("itemid", LongType(), True),
    StructField("transactionid", DoubleType(), True),
])

PROPS_SCHEMA = StructType([
    StructField("timestamp", LongType(), True),
    StructField("itemid", LongType(), True),
    StructField("property", StringType(), True),
    StructField("value", StringType(), True),
])


class PeakMemoryMonitor:
    """Memantau peak RSS (MB) proses Python + seluruh child process (termasuk JVM PySpark)."""

    def __init__(self, interval: float = 0.05):
        self.interval = interval
        self.baseline_mb = 0.0
        self.peak_mb = 0.0
        self._stop = threading.Event()
        self._thread = None

    def _current_rss_mb(self) -> float:
        proc = psutil.Process(os.getpid())
        rss = proc.memory_info().rss
        for child in proc.children(recursive=True):
            try:
                rss += child.memory_info().rss
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass
        return rss / (1024 ** 2)

    def _poll(self):
        while not self._stop.is_set():
            try:
                mb = self._current_rss_mb()
                if mb > self.peak_mb:
                    self.peak_mb = mb
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass
            time.sleep(self.interval)

    def __enter__(self):
        gc.collect()
        self.baseline_mb = self._current_rss_mb()
        self.peak_mb = self.baseline_mb
        self._thread = threading.Thread(target=self._poll, daemon=True)
        self._thread.start()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=1.0)


def _build_category_hierarchy(category_csv: Path) -> pd.DataFrame:
    cat_df = pd.read_csv(category_csv)
    parent_map = dict(zip(cat_df["categoryid"], cat_df["parentid"]))

    def root_and_depth(cid):
        depth, curr, visited = 0, cid, set()
        while pd.notna(parent_map.get(curr)) and curr not in visited:
            visited.add(curr)
            curr = int(parent_map[curr])
            depth += 1
        return int(curr), depth

    roots, depths = zip(*[root_and_depth(c) for c in cat_df["categoryid"]])
    cat_df["parentid"] = cat_df["parentid"].astype("Int64")
    cat_df["root_categoryid"] = pd.Series(roots, dtype="int64")
    cat_df["category_depth"] = pd.Series(depths, dtype="int32")
    return cat_df


def benchmark_pandas_once(
    events_csv: Path, props_csv: Path, category_csv: Path, out_dir: Path
) -> dict:
    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    with PeakMemoryMonitor() as mem:
        # 1. READ & FILTER
        t0 = time.perf_counter()
        events = pd.read_csv(events_csv)
        cat_df = _build_category_hierarchy(category_csv)

        filtered_chunks = []
        for chunk in pd.read_csv(props_csv, chunksize=1_000_000):
            sub = chunk[
                (chunk["timestamp"] < TRAIN_END_TS)
                & (chunk["property"].isin(["categoryid", "available"]))
            ]
            if not sub.empty:
                filtered_chunks.append(sub)
        props = (
            pd.concat(filtered_chunks, ignore_index=True)
            if filtered_chunks
            else pd.DataFrame(columns=["timestamp", "itemid", "property", "value"])
        )
        t_read = time.perf_counter() - t0

        # 2. TRANSFORM (Dedup -> Feature -> Aggregate -> Metadata Snapshot & Join)
        t1 = time.perf_counter()
        events = events.drop_duplicates()
        events["event_dt"] = pd.to_datetime(events["timestamp"], unit="ms", utc=True)

        inter = (
            events.assign(
                view_count=(events["event"] == "view").astype("int32"),
                addtocart_count=(events["event"] == "addtocart").astype("int32"),
                transaction_count=(events["event"] == "transaction").astype("int32"),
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
        inter["total_events"] = (
            inter["view_count"] + inter["addtocart_count"] + inter["transaction_count"]
        )

        # Snapshot terbaru per (itemid, property)
        latest_props = (
            props.sort_values("timestamp")
            .drop_duplicates(subset=["itemid", "property"], keep="last")
        )
        cat_snap = latest_props[latest_props["property"] == "categoryid"][["itemid", "value"]].rename(
            columns={"value": "categoryid"}
        )
        cat_snap["categoryid"] = pd.to_numeric(cat_snap["categoryid"], errors="coerce").astype("Int64")

        avail_snap = latest_props[latest_props["property"] == "available"][["itemid", "value"]].rename(
            columns={"value": "available"}
        )
        avail_snap["available"] = pd.to_numeric(avail_snap["available"], errors="coerce").astype("Int8")

        item_features = (
            pd.merge(cat_snap, avail_snap, on="itemid", how="outer")
            .merge(
                cat_df[["categoryid", "parentid", "root_categoryid", "category_depth"]],
                on="categoryid",
                how="left",
            )
        )
        enriched = inter.merge(
            item_features[["itemid", "categoryid", "root_categoryid", "available"]],
            on="itemid",
            how="left",
        )
        t_transform = time.perf_counter() - t1

        # 3. WRITE PARQUET
        t2 = time.perf_counter()
        events.to_parquet(out_dir / "cleaned_events.parquet", index=False)
        enriched.to_parquet(out_dir / "enriched_interactions.parquet", index=False)
        item_features.to_parquet(out_dir / "item_features.parquet", index=False)
        t_write = time.perf_counter() - t2

        validation = {
            "cleaned_events_rows": int(len(events)),
            "enriched_rows": int(len(enriched)),
            "item_features_rows": int(len(item_features)),
            "sum_view": int(enriched["view_count"].sum()),
            "sum_cart": int(enriched["addtocart_count"].sum()),
            "sum_tx": int(enriched["transaction_count"].sum()),
        }

    del events, props, latest_props, inter, item_features, enriched
    gc.collect()

    return {
        "read_sec": round(t_read, 4),
        "transform_sec": round(t_transform, 4),
        "write_sec": round(t_write, 4),
        "total_sec": round(t_read + t_transform + t_write, 4),
        "baseline_memory_mb": round(mem.baseline_mb, 2),
        "peak_memory_mb": round(mem.peak_mb, 2),
        "delta_memory_mb": round(max(0.0, mem.peak_mb - mem.baseline_mb), 2),
        "validation": validation,
    }


def benchmark_pyspark_once(
    spark: SparkSession,
    events_csv: Path,
    props_csv: Path,
    category_csv: Path,
    out_dir: Path,
) -> dict:
    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    with PeakMemoryMonitor() as mem:
        # 1. READ & FILTER (Explicit schema, materialized ke memori)
        t0 = time.perf_counter()
        events_raw = spark.read.csv(str(events_csv), header=True, schema=EVENTS_SCHEMA).cache()
        _ = events_raw.count()

        cat_spark = spark.createDataFrame(_build_category_hierarchy(category_csv))

        props_filtered = (
            spark.read.csv(str(props_csv), header=True, schema=PROPS_SCHEMA)
            .filter(
                (F.col("timestamp") < TRAIN_END_TS)
                & (F.col("property").isin("categoryid", "available"))
            )
            .cache()
        )
        _ = props_filtered.count()
        t_read = time.perf_counter() - t0

        # 2. TRANSFORM (Dedup -> Feature -> Aggregate -> Metadata Snapshot & Join)
        t1 = time.perf_counter()
        events_clean = (
            events_raw.dropDuplicates()
            .withColumn("event_dt", F.to_timestamp(F.col("timestamp") / 1000.0))
            .cache()
        )

        inter = (
            events_clean.groupBy("visitorid", "itemid")
            .agg(
                F.sum(F.when(F.col("event") == "view", 1).otherwise(0)).cast("int").alias("view_count"),
                F.sum(F.when(F.col("event") == "addtocart", 1).otherwise(0)).cast("int").alias("addtocart_count"),
                F.sum(F.when(F.col("event") == "transaction", 1).otherwise(0)).cast("int").alias("transaction_count"),
                F.min("timestamp").alias("first_timestamp"),
                F.max("timestamp").alias("last_timestamp"),
            )
            .withColumn(
                "total_events",
                F.col("view_count") + F.col("addtocart_count") + F.col("transaction_count"),
            )
        )

        w_latest = Window.partitionBy("itemid", "property").orderBy(F.col("timestamp").desc())
        latest_props = (
            props_filtered.withColumn("rn", F.row_number().over(w_latest))
            .filter(F.col("rn") == 1)
            .drop("rn")
        )
        cat_snap = latest_props.filter(F.col("property") == "categoryid").select(
            "itemid", F.col("value").cast("long").alias("categoryid")
        )
        avail_snap = latest_props.filter(F.col("property") == "available").select(
            "itemid", F.col("value").cast("int").alias("available")
        )

        item_features = (
            cat_snap.join(avail_snap, on="itemid", how="full_outer")
            .join(
                cat_spark.select("categoryid", "parentid", "root_categoryid", "category_depth"),
                on="categoryid",
                how="left",
            )
            .cache()
        )

        enriched = (
            inter.join(
                item_features.select("itemid", "categoryid", "root_categoryid", "available"),
                on="itemid",
                how="left",
            )
            .cache()
        )

        # Action untuk memaksa eksekusi penuh tahap transform
        n_clean = events_clean.count()
        n_items = item_features.count()
        agg_row = enriched.agg(
            F.count("*").alias("n_rows"),
            F.sum("view_count").alias("sum_view"),
            F.sum("addtocart_count").alias("sum_cart"),
            F.sum("transaction_count").alias("sum_tx"),
        ).collect()[0]
        t_transform = time.perf_counter() - t1

        # 3. WRITE PARQUET
        t2 = time.perf_counter()
        events_clean.write.mode("overwrite").parquet(str(out_dir / "cleaned_events.parquet"))
        enriched.write.mode("overwrite").parquet(str(out_dir / "enriched_interactions.parquet"))
        item_features.write.mode("overwrite").parquet(str(out_dir / "item_features.parquet"))
        t_write = time.perf_counter() - t2

        validation = {
            "cleaned_events_rows": int(n_clean),
            "enriched_rows": int(agg_row["n_rows"]),
            "item_features_rows": int(n_items),
            "sum_view": int(agg_row["sum_view"]),
            "sum_cart": int(agg_row["sum_cart"]),
            "sum_tx": int(agg_row["sum_tx"]),
        }

        # Bersihkan seluruh cache Spark sebelum iterasi berikutnya
        events_raw.unpersist(blocking=True)
        props_filtered.unpersist(blocking=True)
        events_clean.unpersist(blocking=True)
        item_features.unpersist(blocking=True)
        enriched.unpersist(blocking=True)

    gc.collect()

    return {
        "read_sec": round(t_read, 4),
        "transform_sec": round(t_transform, 4),
        "write_sec": round(t_write, 4),
        "total_sec": round(t_read + t_transform + t_write, 4),
        "baseline_memory_mb": round(mem.baseline_mb, 2),
        "peak_memory_mb": round(mem.peak_mb, 2),
        "delta_memory_mb": round(max(0.0, mem.peak_mb - mem.baseline_mb), 2),
        "validation": validation,
    }
