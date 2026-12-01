# %%writefile /content/drive/MyDrive/shopwise-recommendation-system/dashboard/app.py
import json
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(
    page_title="ShopWise — E-Commerce Recommendation & Big Data Benchmark",
    page_icon="🛒",
    layout="wide",
)

# Resolve root direktori proyek secara otomatis (bekerja dari root, dashboard/, maupun dashboard/pages/)
def resolve_project_root(file_path: Path) -> Path:
    """Cari direktori root proyek yang berisi benchmark/results dan data/processed/dashboard."""
    resolved = file_path.resolve()
    for candidate in resolved.parents:
        if (candidate / "benchmark" / "results").is_dir() and (
            candidate / "data" / "processed" / "dashboard"
        ).is_dir():
            return candidate
    return resolved.parents[2]


ROOT_DIR = resolve_project_root(Path(__file__))
RESULTS_DIR = ROOT_DIR / "benchmark" / "results"
DASH_DATA_DIR = ROOT_DIR / "data" / "processed" / "dashboard"


@st.cache_data
def load_json(path: Path) -> dict:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


@st.cache_data
def load_csv(path: Path) -> pd.DataFrame:
    return pd.read_csv(path)


@st.cache_data
def load_parquet(path: Path) -> pd.DataFrame:
    return pd.read_parquet(path)


# Muat seluruh artefak eksperimen
try:
    profiling = load_json(RESULTS_DIR / "01_profiling_summary.json")
    preproc_val = load_json(RESULTS_DIR / "02_preprocessing_validation.json")
    fe_summary = load_json(RESULTS_DIR / "03_feature_engineering_summary.json")
    cf_val_df = load_csv(RESULTS_DIR / "04_cf_validation_table.csv")
    alpha_df = load_csv(RESULTS_DIR / "06_hybrid_alpha_tuning.csv")
    test_primary_df = load_csv(RESULTS_DIR / "07_final_test_primary_table.csv")
    test_tx_df = load_csv(RESULTS_DIR / "07_final_test_tx_table.csv")
    bench_summary = load_json(RESULTS_DIR / "08_benchmark_summary.json")

    demo_hist = load_parquet(DASH_DATA_DIR / "demo_train_history.parquet")
    demo_gt = load_parquet(DASH_DATA_DIR / "demo_test_ground_truth.parquet")
    demo_recs = load_parquet(DASH_DATA_DIR / "demo_recommendations.parquet")
    demo_meta = load_parquet(DASH_DATA_DIR / "demo_item_metadata.parquet")
except FileNotFoundError as e:
    st.error(f"Artefak eksperimen tidak ditemukan: {e}. Pastikan folder benchmark/results dan data/processed/dashboard sudah tersinkronisasi.")
    st.stop()

# Sidebar Navigasi
st.sidebar.title("🛒 ShopWise")
st.sidebar.caption("E-Commerce Recommendation System & Big Data Pipeline Prototype")
page = st.sidebar.radio(
    "Navigasi Halaman",
    [
        "1. Overview",
        "2. User Explorer",
        "3. Recommendations",
        "4. Model Comparison",
        "5. Evaluation",
        "6. Benchmark (Pandas vs PySpark)",
    ],
)
st.sidebar.markdown("---")
st.sidebar.info(
    "**Konfigurasi Terkunci (Validation):**\n"
    "- Best CF Scheme: `W1` (1:1:1)\n"
    "- Best Hybrid: `alpha = 0.3`\n"
    "- Split: Temporal (Train / Val / Test)"
)

# ==============================================================================
# HALAMAN 1: OVERVIEW
# ==============================================================================
if page == "1. Overview":
    st.title("ShopWise — Ringkasan Proyek & Dataset")
    st.markdown(
        "Prototipe sistem rekomendasi e-commerce berbasis *implicit feedback* (**Retailrocket Dataset**) "
        "yang menggabungkan penelitian **Data Mining** (Pembobotan Implicit Feedback & Hybrid Recommendation) "
        "dan **Big Data** (Benchmark Preprocessing Pandas vs Apache PySpark)."
    )

    ev = profiling["events_analysis"]
    meta = profiling["metadata_analysis"]

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Clean Events", f"{preproc_val['pandas_stats']['cleaned_events_rows']:,}")
    c2.metric("Unique Visitors", f"{ev['unique_users']:,}")
    c3.metric("Unique Items", f"{ev['unique_items']:,}")
    c4.metric("Matrix Sparsity", f"{ev['sparsity']*100:.5f}%")

    c5, c6, c7, c8 = st.columns(4)
    c5.metric("Item Metadata Rows", f"{meta['total_rows_combined']:,}")
    c6.metric("Metadata Coverage (Train)", f"{fe_summary['metadata_coverage_train_pct']}%")
    c7.metric("Durasi Dataset", f"{ev['duration_days']} hari")
    c8.metric("Model Tersedia", "4 Keluarga (E0–E5)")

    col_left, col_right = st.columns(2)
    with col_left:
        dist_df = pd.DataFrame({
            "Event": list(ev["event_distribution"].keys()),
            "Count": list(ev["event_distribution"].values()),
            "Pct (%)": list(ev["event_distribution_pct"].values()),
        })
        fig = px.bar(
            dist_df,
            x="Event",
            y="Count",
            text="Pct (%)",
            color="Event",
            title="Distribusi Jenis Interaksi (Implicit Feedback)",
        )
        fig.update_traces(texttemplate="%{text}%", textposition="outside")
        st.plotly_chart(fig, use_container_width=True)

    with col_right:
        monthly_df = pd.DataFrame.from_dict(ev["monthly_events"], orient="index").reset_index()
        monthly_df = monthly_df.rename(columns={"index": "Bulan"})
        monthly_melt = monthly_df.melt(id_vars="Bulan", var_name="Event", value_name="Count")
        fig2 = px.line(
            monthly_melt,
            x="Bulan",
            y="Count",
            color="Event",
            markers=True,
            log_y=True,
            title="Tren Interaksi Bulanan (Skala Log)",
        )
        st.plotly_chart(fig2, use_container_width=True)

    st.subheader("Ringkasan Temporal Split & Model")
    split_df = pd.DataFrame([
        {"Split": "Training (< 2015-08-08)", "User-Item Pairs": preproc_val["pandas_stats"]["train_interactions_rows"], "Fungsi": "Pelatihan model & snapshot metadata bebas leakage"},
        {"Split": "Validation (2015-08-08 s.d. 2015-08-29)", "User-Item Pairs": preproc_val["pandas_stats"]["val_interactions_rows"], "Fungsi": "Pemilihan skema bobot CF & tuning alpha Hybrid"},
        {"Split": "Test (>= 2015-08-29)", "User-Item Pairs": preproc_val["pandas_stats"]["test_interactions_rows"], "Fungsi": "Evaluasi akhir terkunci (377 warm-start users)"},
    ])
    st.dataframe(split_df, use_container_width=True, hide_index=True)

# ==============================================================================
# HALAMAN 2: USER EXPLORER
# ==============================================================================
elif page == "2. User Explorer":
    st.title("User Explorer")
    st.caption("Menjelajahi riwayat interaksi training dan aktivitas ground truth test untuk 377 warm-start test users.")

    # Urutkan visitor berdasarkan jumlah interaksi terbanyak agar mudah dieksplorasi
    user_activity = (
        demo_hist.groupby("visitorid")
        .agg(
            total_items=("itemid", "nunique"),
            views=("view_count", "sum"),
            carts=("addtocart_count", "sum"),
            txs=("transaction_count", "sum"),
        )
        .reset_index()
        .sort_values(["txs", "carts", "total_items"], ascending=False)
    )

    # Filter opsional: tampilkan user yang punya hit di Hybrid
    hits_by_user = (
        demo_recs[demo_recs["model"].str.startswith("Hybrid") & demo_recs["is_relevant_in_test"]]
        ["visitorid"]
        .unique()
    )
    only_hits = st.checkbox(f"Tampilkan hanya user dengan hit relevan pada Hybrid Top-10 ({len(hits_by_user)} user)", value=False)
    candidate_visitors = [v for v in user_activity["visitorid"].tolist() if (not only_hits or v in set(hits_by_user))]

    selected_vid = st.selectbox("Pilih Visitor ID", candidate_visitors)

    u_hist = demo_hist[demo_hist["visitorid"] == selected_vid].merge(
        demo_meta[["itemid", "categoryid", "root_categoryid", "available"]],
        on="itemid",
        how="left",
    )
    u_gt = demo_gt[demo_gt["visitorid"] == selected_vid].merge(
        demo_meta[["itemid", "categoryid", "root_categoryid"]],
        on="itemid",
        how="left",
    )

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Item Interaksi (Train)", int(u_hist["itemid"].nunique()))
    m2.metric("Total View (Train)", int(u_hist["view_count"].sum()))
    m3.metric("Total Add-to-Cart (Train)", int(u_hist["addtocart_count"].sum()))
    m4.metric("Total Transaction (Train)", int(u_hist["transaction_count"].sum()))

    st.subheader("Riwayat Interaksi pada Periode Training")
    st.dataframe(
        u_hist[["itemid", "categoryid", "root_categoryid", "view_count", "addtocart_count", "transaction_count", "total_events"]]
        .sort_values("total_events", ascending=False),
        use_container_width=True,
        hide_index=True,
    )

    st.subheader("Item Relevan Aktual pada Periode Test (Add-to-Cart / Transaction)")
    st.dataframe(
        u_gt[["itemid", "categoryid", "root_categoryid", "view_count", "addtocart_count", "transaction_count"]],
        use_container_width=True,
        hide_index=True,
    )

# ==============================================================================
# HALAMAN 3: RECOMMENDATIONS
# ==============================================================================
elif page == "3. Recommendations":
    st.title("Top-N Recommendations Explorer")

    hits_by_user = set(
        demo_recs[demo_recs["model"].str.startswith("Hybrid") & demo_recs["is_relevant_in_test"]]["visitorid"].unique()
    )
    all_vids = sorted(demo_recs["visitorid"].unique().tolist(), key=lambda v: (v not in hits_by_user, v))

    col1, col2, col3 = st.columns([2, 2, 1])
    with col1:
        selected_vid = st.selectbox("Pilih Visitor ID (user dengan hit Hybrid di bagian atas)", all_vids)
    with col2:
        models_avail = demo_recs["model"].unique().tolist()
        selected_model = st.selectbox("Pilih Metode Rekomendasi", models_avail, index=len(models_avail) - 1)
    with col3:
        top_n = st.slider("Top-N", min_value=5, max_value=10, value=10)

    u_recs = (
        demo_recs[(demo_recs["visitorid"] == selected_vid) & (demo_recs["model"] == selected_model)]
        .sort_values("rank")
        .head(top_n)
        .merge(demo_meta[["itemid", "categoryid", "root_categoryid", "available"]], on="itemid", how="left")
    )

    n_hits = int(u_recs["is_relevant_in_test"].sum())
    st.metric(f"Hit Relevan pada Top-{top_n} ({selected_model})", f"{n_hits} item")

    st.dataframe(
        u_recs[["rank", "itemid", "score", "categoryid", "root_categoryid", "is_relevant_in_test"]],
        use_container_width=True,
        hide_index=True,
    )

    st.subheader("Perbandingan Cepat Top-5 Antar Metode untuk User Ini")
    comp_cols = st.columns(len(models_avail))
    for col, m_name in zip(comp_cols, models_avail):
        sub = demo_recs[(demo_recs["visitorid"] == selected_vid) & (demo_recs["model"] == m_name)].sort_values("rank").head(5)
        with col:
            st.markdown(f"**{m_name}**")
            st.dataframe(sub[["rank", "itemid", "score", "is_relevant_in_test"]], use_container_width=True, hide_index=True)

# ==============================================================================
# HALAMAN 4: MODEL COMPARISON
# ==============================================================================
elif page == "4. Model Comparison":
    st.title("Perbandingan Model Rekomendasi (Locked Test Set)")

    key_models = ["Popularity", "CF_view_only", "CF_W1", "CBF_CategoryHierarchy", "Hybrid_alpha_0.3"]
    comp_df = test_primary_df[test_primary_df["Model"].isin(key_models)].copy()

    c1, c2, c3, c4 = st.columns(4)
    hyb_row = comp_df[comp_df["Model"] == "Hybrid_alpha_0.3"].iloc[0]
    cf_row = comp_df[comp_df["Model"] == "CF_W1"].iloc[0]
    c1.metric("Best NDCG@10 (Hybrid)", f"{hyb_row['NDCG@10']:.4f}", f"+{(hyb_row['NDCG@10']/cf_row['NDCG@10']-1)*100:.1f}% vs CF_W1")
    c2.metric("Best Recall@20 (Hybrid)", f"{hyb_row['R@20']:.4f}", f"+{(hyb_row['R@20']/cf_row['R@20']-1)*100:.1f}% vs CF_W1")
    c3.metric("Best MAP@10 (Hybrid)", f"{hyb_row['MAP@10']:.4f}", f"+{(hyb_row['MAP@10']/cf_row['MAP@10']-1)*100:.1f}% vs CF_W1")
    c4.metric("Coverage@20 (Hybrid)", f"{hyb_row['Cov@20']*100:.2f}%", f"Fallback {hyb_row['Fallback(%)']}%")

    melt_df = comp_df.melt(
        id_vars="Model",
        value_vars=["NDCG@5", "NDCG@10", "NDCG@20", "R@10", "MAP@10"],
        var_name="Metrik",
        value_name="Skor",
    )
    fig = px.bar(
        melt_df,
        x="Model",
        y="Skor",
        color="Metrik",
        barmode="group",
        title="Perbandingan Metrik Ranking pada Locked Test Set (n=377 users)",
    )
    st.plotly_chart(fig, use_container_width=True)

    st.subheader("Tabel Lengkap Evaluasi Primary (addtocart + transaction)")
    st.dataframe(test_primary_df, use_container_width=True, hide_index=True)

    st.subheader("Analisis Sensitivitas (transaction-only, n=136 users)")
    st.dataframe(test_tx_df, use_container_width=True, hide_index=True)

# ==============================================================================
# HALAMAN 5: EVALUATION
# ==============================================================================
elif page == "5. Evaluation":
    st.title("Eksperimen Sensitivitas Bobot & Tuning Alpha (Validation Set)")

    col1, col2 = st.columns(2)
    with col1:
        st.subheader("E1 & E2: Pengaruh Skema Bobot Implicit Feedback")
        cf_melt = cf_val_df.melt(
            id_vars="model",
            value_vars=["NDCG@5", "NDCG@10", "NDCG@20"],
            var_name="Metrik",
            value_name="Skor",
        )
        fig_w = px.bar(
            cf_melt,
            x="model",
            y="Skor",
            color="Metrik",
            barmode="group",
            title="Sensitivitas Bobot CF vs Popularity (Validation)",
        )
        st.plotly_chart(fig_w, use_container_width=True)
        st.dataframe(cf_val_df, use_container_width=True, hide_index=True)

    with col2:
        st.subheader("E4 & E5: Grid Search Alpha Hybrid (0 = CBF, 1 = CF)")
        fig_a = px.line(
            alpha_df,
            x="alpha",
            y=["NDCG@5", "NDCG@10", "NDCG@20"],
            markers=True,
            title="Kurva Tuning Alpha Hybrid pada Validation Set",
        )
        fig_a.add_vline(x=0.3, line_dash="dash", line_color="red", annotation_text="Best alpha=0.3")
        st.plotly_chart(fig_a, use_container_width=True)
        st.dataframe(alpha_df, use_container_width=True, hide_index=True)

# ==============================================================================
# HALAMAN 6: BENCHMARK BIG DATA
# ==============================================================================
elif page == "6. Benchmark (Pandas vs PySpark)":
    st.title("Benchmark Big Data: Pandas vs Apache PySpark")

    rt = bench_summary["runtime"]
    st.caption(
        f"Runtime: {rt['environment']} | CPU: {rt['cpu_cores_logical']} logical cores | "
        f"RAM: {rt['ram_total_gb']} GB | Pandas {rt['pandas_version']} vs PySpark {rt['pyspark_version']} | "
        f"{rt['n_repeats']} pengulangan per konfigurasi."
    )

    b_df = pd.DataFrame(bench_summary["summary_table"])
    pd_100 = b_df[(b_df["framework"] == "pandas") & (b_df["sample_pct"] == 100)].iloc[0]
    sp_100 = b_df[(b_df["framework"] == "pyspark") & (b_df["sample_pct"] == 100)].iloc[0]

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Pandas 100% (Median)", f"{pd_100['total_sec_median']:.2f} s", f"Peak RAM {pd_100['peak_memory_mb_median']:.0f} MB")
    c2.metric("PySpark 100% (Median)", f"{sp_100['total_sec_median']:.2f} s", f"Peak RAM {sp_100['peak_memory_mb_median']:.0f} MB")
    c3.metric("Rasio Waktu (100%)", f"{sp_100['total_sec_median']/pd_100['total_sec_median']:.2f}x", "Turun dari 5.24x di 25%")
    all_match = all(v["exact_match"] for v in bench_summary["output_consistency"].values())
    c4.metric("Konsistensi Output (H6)", "100% Match" if all_match else "Mismatch", "Semua fraksi 25%–100%")

    col1, col2 = st.columns(2)
    with col1:
        fig_t = px.line(
            b_df,
            x="sample_pct",
            y="total_sec_median",
            color="framework",
            error_y="total_sec_std",
            markers=True,
            title="Median Execution Time vs Ukuran Dataset",
            labels={"sample_pct": "Ukuran Dataset (%)", "total_sec_median": "Waktu (detik)"},
        )
        st.plotly_chart(fig_t, use_container_width=True)

    with col2:
        fig_m = px.line(
            b_df,
            x="sample_pct",
            y="peak_memory_mb_median",
            color="framework",
            markers=True,
            title="Median Peak Memory (RSS) vs Ukuran Dataset",
            labels={"sample_pct": "Ukuran Dataset (%)", "peak_memory_mb_median": "Peak Memory (MB)"},
        )
        st.plotly_chart(fig_m, use_container_width=True)

    # Breakdown tahap pada 100% data
    s100 = b_df[b_df["sample_pct"] == 100].melt(
        id_vars="framework",
        value_vars=["read_sec_median", "transform_sec_median", "write_sec_median"],
        var_name="Tahap",
        value_name="Detik",
    )
    fig_stage = px.bar(
        s100,
        x="framework",
        y="Detik",
        color="Tahap",
        title="Breakdown Waktu per Tahap pada 100% Dataset (23,03 Juta Baris)",
    )
    st.plotly_chart(fig_stage, use_container_width=True)

    st.subheader("Tabel Lengkap Hasil Benchmark")
    st.dataframe(b_df, use_container_width=True, hide_index=True)

    st.info(
        "**Batasan Interpretasi:** PySpark dijalankan dengan mode `local[*]` pada satu VM Google Colab (2 CPU cores). "
        "Hasil ini mencerminkan overhead eksekusi Spark di satu mesin dan efisiensi amortisasi overhead saat skala data naik "
        "(throughput Spark naik +48% dari 25% ke 100%), bukan pembuktian skalabilitas cluster multi-node."
    )