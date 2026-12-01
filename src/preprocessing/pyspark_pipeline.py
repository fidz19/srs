from pathlib import Path
import pandas as pd
from pyspark.sql import SparkSession, DataFrame, Window
from pyspark.sql import functions as F

TRAIN_END_TS = int(pd.Timestamp("2015-08-08 00:00:00+00:00").value // 10**6)
VAL_END_TS = int(pd.Timestamp("2015-08-29 00:00:00+00:00").value // 10**6)


def create_spark_session(app_name: str = "ShopWise-Preprocessing") -> SparkSession:
    return (
        SparkSession.builder
        .appName(app_name)
        .master("local[*]")
        .config("spark.driver.memory", "6g")
        .config("spark.sql.shuffle.partitions", "8")
        .config("spark.sql.session.timeZone", "UTC")
        .getOrCreate()
    )


def aggregate_interactions_spark(df: DataFrame) -> DataFrame:
    return (
        df.groupBy("visitorid", "itemid")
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


def build_category_features_spark(spark: SparkSession, category_csv: Path) -> DataFrame:
    # category_tree hanya 1.669 baris; bangun hierarki lalu konversi ke Spark DataFrame
    cat_pd = pd.read_csv(category_csv)
    parent_map = dict(zip(cat_pd["categoryid"], cat_pd["parentid"]))

    def get_root_and_depth(cid):
        depth = 0
        curr = cid
        visited = set()
        while pd.notna(parent_map.get(curr)) and curr not in visited:
            visited.add(curr)
            curr = int(parent_map[curr])
            depth += 1
        return int(curr), depth

    roots, depths = zip(*[get_root_and_depth(c) for c in cat_pd["categoryid"]])
    cat_pd["parentid"] = cat_pd["parentid"].astype("Int64")
    cat_pd["root_categoryid"] = pd.Series(roots, dtype="int64")
    cat_pd["category_depth"] = pd.Series(depths, dtype="int32")
    return spark.createDataFrame(cat_pd)


def run_pyspark_pipeline(
    spark: SparkSession, raw_dir: Path, out_dir: Path, sample_frac: float = 1.0
) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)

    # 1. Baca & bersihkan events
    events = (
        spark.read.csv(str(raw_dir / "events.csv"), header=True, inferSchema=True)
        .dropDuplicates()
        .withColumn("event_dt", F.to_timestamp(F.col("timestamp") / 1000.0))
    )

    if sample_frac < 1.0:
        w_ord = Window.orderBy("timestamp", "visitorid", "itemid")
        total = events.count()
        n_keep = int(total * sample_frac)
        events = (
            events.withColumn("_rn", F.row_number().over(w_ord))
            .filter(F.col("_rn") <= n_keep)
            .drop("_rn")
        )

    events.cache()

    # 2. Temporal split
    train_ev = events.filter(F.col("timestamp") < TRAIN_END_TS)
    val_ev = events.filter((F.col("timestamp") >= TRAIN_END_TS) & (F.col("timestamp") < VAL_END_TS))
    test_ev = events.filter(F.col("timestamp") >= VAL_END_TS)

    # 3. Agregasi user-item
    all_inter = aggregate_interactions_spark(events)
    train_inter = aggregate_interactions_spark(train_ev)
    val_inter = aggregate_interactions_spark(val_ev)
    test_inter = aggregate_interactions_spark(test_ev)

    # 4. Fitur kategori & item (point-in-time snapshot < TRAIN_END_TS)
    cat_features = build_category_features_spark(spark, raw_dir / "category_tree.csv")

    props = spark.read.csv(
        [
            str(raw_dir / "item_properties_part1.csv"),
            str(raw_dir / "item_properties_part2.csv"),
        ],
        header=True,
        inferSchema=True,
    ).filter(
        (F.col("timestamp") < TRAIN_END_TS)
        & (F.col("property").isin("categoryid", "available"))
    )

    w_latest = Window.partitionBy("itemid", "property").orderBy(F.col("timestamp").desc())
    latest_props = (
        props.withColumn("rn", F.row_number().over(w_latest))
        .filter(F.col("rn") == 1)
        .drop("rn")
    )

    cat_snap = (
        latest_props.filter(F.col("property") == "categoryid")
        .select("itemid", F.col("value").cast("long").alias("categoryid"))
    )
    avail_snap = (
        latest_props.filter(F.col("property") == "available")
        .select("itemid", F.col("value").cast("int").alias("available"))
    )

    item_features = (
        cat_snap.join(avail_snap, on="itemid", how="full_outer")
        .join(
            cat_features.select("categoryid", "parentid", "root_categoryid", "category_depth"),
            on="categoryid",
            how="left",
        )
    )

    # 5. Ekspor 7 file Parquet
    events.write.mode("overwrite").parquet(str(out_dir / "cleaned_events.parquet"))
    all_inter.write.mode("overwrite").parquet(str(out_dir / "user_item_interactions.parquet"))
    train_inter.write.mode("overwrite").parquet(str(out_dir / "train_interactions.parquet"))
    val_inter.write.mode("overwrite").parquet(str(out_dir / "validation_interactions.parquet"))
    test_inter.write.mode("overwrite").parquet(str(out_dir / "test_interactions.parquet"))
    cat_features.write.mode("overwrite").parquet(str(out_dir / "category_features.parquet"))
    item_features.write.mode("overwrite").parquet(str(out_dir / "item_features.parquet"))

    stats = {
        "cleaned_events_rows": events.count(),
        "all_interactions_rows": all_inter.count(),
        "train_interactions_rows": train_inter.count(),
        "val_interactions_rows": val_inter.count(),
        "test_interactions_rows": test_inter.count(),
        "category_features_rows": cat_features.count(),
        "item_features_rows": item_features.count(),
    }

    events.unpersist()
    return stats
