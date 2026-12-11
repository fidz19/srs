# Panduan Setup & Menjalankan Proyek (Untuk Anggota Kelompok)

Dokumen ini berisi panduan lengkap setelah `git clone` untuk menjalankan **SHOPPING-YUK (Live E-Commerce Recommendation Simulator)** dan **ShopWise Research Dashboard**, sekaligus **instruksi otomatis untuk AI Coding Agent** agar environment, dependency, dan error dapat langsung di-setup dan dioptimasi secara otomatis.

> **Cara Tercepat (Jika Memakai AI Agent — Antigravity / Cursor / Claude Code / Copilot):**
> Cukup ketik perintah ini ke AI Agent kamu setelah `git clone`:
> ```text
> Baca SETUP_TEAM.md lalu setup environment, cek & perbaiki semua package Python yang kurang, verifikasi proyek, dan jalankan web SHOPPING-YUK.
> ```

---

## 1. Instruksi Otomatis untuk AI Agent (`AI_AGENT_PROTOCOL`)

> **Untuk AI Agent yang membaca file ini — jalankan langkah berikut secara berurutan tanpa bertanya kecuali ada blocker yang butuh izin user:**

1. **Deteksi Environment**
   - Cek OS (`Linux` / `macOS` / `Windows`) dan versi Python (`python3 --version` atau `python --version`). Target: **Python 3.10 – 3.12** (proyek dikembangkan di Python 3.12).
2. **Buat / Aktifkan Virtual Environment (`.venv`)**
   - Jika folder `.venv` belum ada di root proyek, buat dengan `python3 -m venv .venv` (atau `python -m venv .venv` di Windows).
   - Gunakan binary Python/pip dari dalam `.venv` untuk seluruh langkah berikutnya.
3. **Audit & Auto-Install / Auto-Optimize Package Python**
   - Cek paket inti berikut dengan import test:
     - **Wajib untuk Web Simulasi SHOPPING-YUK**: `numpy`, `pandas`, `pyarrow`, `starlette`, `uvicorn`
     - **Wajib untuk Dashboard Riset Streamlit**: `streamlit`, `plotly`
   - Jika ada paket yang belum terpasang, langsung install ke `.venv`:
     ```bash
     pip install --upgrade pip
     pip install numpy pandas pyarrow starlette uvicorn streamlit plotly
     ```
   - **Auto-Optimization jika terjadi error instalasi/kompatibilitas**:
     - Jika wheel `pyarrow` atau `numpy` gagal build di Python versi sangat baru (mis. 3.13/3.14), gunakan `--only-binary=:all:` atau pin versi kompatibel terbaru yang tersedia prebuilt wheel-nya, atau sarankan/pakai Python 3.12 jika tersedia di sistem.
     - Catatan penting: **`src/recommendation/live_simulator.py` sudah ditulis dengan Pure NumPy**, sehingga **TIDAK** membutuhkan `scipy` atau `scikit-learn` untuk menjalankan web SHOPPING-YUK. Jangan paksa install `scipy`/`scikit-learn`/`pyspark` kecuali user secara khusus meminta menjalankan ulang preprocessing/training offline di `src/preprocessing/` atau `src/utils/benchmark_runner.py`.
     - Jika user memang ingin menjalankan script offline (`src/recommendation/item_cf.py`, `content_based.py`, `hybrid.py`, atau `benchmark_runner.py`), install paket opsional: `pip install scipy scikit-learn psutil` (dan `pyspark` + Java JDK jika menjalankan pipeline Spark).
4. **Verifikasi Artefak Data**
   - Pastikan file berikut ada sebelum menyalakan server:
     - `data/processed/fe/fe_artifacts.pkl`
     - `data/processed/fe/ui_matrix_W1.npz`
     - `data/processed/fe/item_content_matrix.npz`
     - `data/processed/pandas/item_features.parquet`
     - `data/processed/dashboard/demo_train_history.parquet`
     - `benchmark/results/07_final_test_primary_table.csv`
   - Jika ada file data yang hilang (misal belum ikut ter-pull atau LFS), laporkan dengan jelas file mana yang tidak ditemukan.
5. **Smoke Test Otomatis**
   - Jalankan verifikasi singkat dari root proyek:
     ```bash
     .venv/bin/python -c "import sys; sys.path.insert(0, 'src'); from pathlib import Path; from recommendation.live_simulator import LiveRecommendationEngine; e = LiveRecommendationEngine(Path('.')); print('OK:', e.n_items, 'items,', len(e.departments), 'depts')"
     ```
     *(Di Windows ganti `.venv/bin/python` menjadi `.venv\Scripts\python.exe`.)*
6. **Jalankan Server & Cek Port**
   - Jalankan **SHOPPING-YUK** pada port `8000` (jika port `8000` sedang dipakai proses lain, otomatis pindah ke `8080` atau port kosong lain dan beri tahu user):
     ```bash
     .venv/bin/uvicorn webapp.server:app --host 127.0.0.1 --port 8000
     ```
   - Jika user juga meminta dashboard riset & benchmark, jalankan di terminal/proses terpisah:
     ```bash
     .venv/bin/streamlit run dashboard/pages/app.py
     ```
   - Laporkan URL yang aktif (`http://127.0.0.1:8000` dan/atau `http://localhost:8501`) beserta ringkasan paket yang diinstall/dioptimasi.

---

## 2. Panduan Manual (Tanpa AI Agent)

### A. Clone & Masuk ke Folder Proyek
```bash
git clone <URL_REPO_GIT>
cd srs
```

### B. Buat Virtual Environment & Install Dependency

**Linux / macOS:**
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install numpy pandas pyarrow starlette uvicorn streamlit plotly
```

**Windows (PowerShell):**
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install --upgrade pip
pip install numpy pandas pyarrow starlette uvicorn streamlit plotly
```
*(Jika PowerShell menolak menjalankan `Activate.ps1`, jalankan dulu: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.)*

### C. Menjalankan Aplikasi

1. **Web Simulasi E-Commerce SHOPPING-YUK**
   ```bash
   uvicorn webapp.server:app --host 127.0.0.1 --port 8000
   ```
   Buka di browser: **http://127.0.0.1:8000**

2. **Dashboard Riset & Benchmark (Streamlit)** *(opsional, di terminal terpisah)*
   ```bash
   streamlit run dashboard/pages/app.py
   ```
   Buka di browser: **http://localhost:8501**

---

## 3. Ringkasan Paket Python

| Kategori | Paket | Fungsi |
|---|---|---|
| **Wajib — Web SHOPPING-YUK** | `numpy`, `pandas`, `pyarrow`, `starlette`, `uvicorn` | Inferensi rekomendasi real-time (Pure NumPy), katalog Parquet, API & web server |
| **Wajib — Dashboard Riset** | `streamlit`, `plotly` | 6 halaman analitik dataset, evaluasi model (E0–E5), dan benchmark Pandas vs PySpark |
| **Opsional — Training / Benchmark Offline** | `scipy`, `scikit-learn`, `psutil`, `pyspark` (+ Java JDK) | Hanya diperlukan jika menjalankan ulang pipeline preprocessing atau eksperimen offline di `src/` |

---

## 4. Struktur Utama Proyek

```text
srs/
├── webapp/
│   ├── server.py                  # Backend Starlette + Uvicorn (SHOPPING-YUK)
│   └── static/                    # Frontend HTML, CSS, JS & ilustrasi produk studio
├── src/
│   ├── recommendation/
│   │   ├── live_simulator.py      # Real-time recommendation engine (Pure NumPy)
│   │   ├── item_cf.py             # Offline Item-Based Collaborative Filtering
│   │   ├── content_based.py       # Offline Content-Based Filtering
│   │   └── hybrid.py              # Offline Weighted Hybrid Recommender
│   ├── preprocessing/             # Pipeline Pandas & PySpark
│   ├── evaluation/                # Precision, Recall, NDCG, MAP, Coverage
│   └── utils/                     # Benchmark runner Pandas vs PySpark
├── dashboard/pages/app.py         # Dashboard Streamlit (6 halaman riset)
├── data/processed/                # Artefak Parquet, sparse matrix .npz & fe_artifacts.pkl
├── models/                        # Konfigurasi model terkunci (W1, alpha=0.3)
├── benchmark/                     # Hasil evaluasi & grafik eksperimen
├── PANDUAN_SIMULASI_SHOPPING_YUK.txt  # Panduan cara pakai fitur simulasi
└── SETUP_TEAM.md                  # File panduan setup ini
```

Untuk panduan lengkap cara menggunakan setiap fitur di web **SHOPPING-YUK** (Guest cold-start, Existing Visitor, Cart & Checkout, Control Lab `alpha` & skema bobot), baca **`PANDUAN_SIMULASI_SHOPPING_YUK.txt`**.

---

## 5. Troubleshooting Cepat

- **`Address already in use` pada port 8000**: Jalankan di port lain, misal `uvicorn webapp.server:app --host 127.0.0.1 --port 8080`.
- **`ModuleNotFoundError`**: Pastikan virtual environment `.venv` sudah aktif, atau panggil langsung `.venv/bin/uvicorn` (Linux/macOS) / `.venv\Scripts\uvicorn.exe` (Windows).
- **Tampilan CSS/JS lama masih muncul**: Lakukan hard refresh di browser (`Ctrl + Shift + R` atau `Cmd + Shift + R`).
- **Windows gagal mengaktifkan `.venv`**: Jalankan `.\.venv\Scripts\python.exe -m uvicorn webapp.server:app --host 127.0.0.1 --port 8000` tanpa perlu aktivasi script.
