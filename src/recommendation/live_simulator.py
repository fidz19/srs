from __future__ import annotations

import hashlib
import pickle
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd


WEIGHT_SCHEMES: dict[str, dict[str, float]] = {
    "W1": {"view": 1.0, "addtocart": 1.0, "transaction": 1.0},
    "W2": {"view": 1.0, "addtocart": 2.0, "transaction": 3.0},
    "W3": {"view": 1.0, "addtocart": 3.0, "transaction": 5.0},
    "W4": {"view": 1.0, "addtocart": 5.0, "transaction": 10.0},
    "view_only": {"view": 1.0, "addtocart": 0.0, "transaction": 0.0},
}

DEPARTMENT_NAMES = [
    "Apparel & Basics",
    "Home & Living",
    "Audio & Tech",
    "Workspace Gear",
    "Footwear Studio",
    "Everyday Carry",
    "Kitchen & Dining",
    "Wellness & Care",
    "Lighting & Decor",
    "Outdoor & Travel",
    "Smart Accessories",
    "Textiles & Linen",
    "Stationery & Print",
    "Fitness & Active",
    "Beauty Essentials",
    "Coffee & Tea",
    "Audio Components",
    "Storage & Modular",
    "Eyewear & Optics",
    "Watches & Time",
    "Books & Media",
    "Garden & Botanical",
    "Kids & Play",
    "Limited Editions",
]

ADJECTIVES = [
    "Minimal",
    "Studio",
    "Essential",
    "Craft",
    "Nordic",
    "Modular",
    "Everyday",
    "Pure",
    "Classic",
    "Prime",
    "Contour",
    "Kinetic",
    "Loom",
    "Monolith",
    "Atelier",
    "Aero",
]

NOUNS_BY_DEPT = {
    "Apparel & Basics": ["Overshirt", "Knit Tee", "Relaxed Trouser", "Merino Crew", "Utility Jacket"],
    "Home & Living": ["Ceramic Vessel", "Woven Throw", "Table Tray", "Stone Coaster Set", "Linen Cushion"],
    "Audio & Tech": ["Wireless Earbuds", "Desk Speaker", "USB-C Dock", "Mechanical Keycap", "DAC Amp"],
    "Workspace Gear": ["Aluminum Stand", "Desk Mat", "Monitor Light", "Cable Organizer", "Laptop Sleeve"],
    "Footwear Studio": ["Low-Top Sneaker", "Suede Loafer", "Trail Runner", "Canvas Slip-On", "Derby Boot"],
    "Everyday Carry": ["Tech Pouch", "Commuter Pack", "Cardholder", "Sling Bag", "Key Organizer"],
    "Kitchen & Dining": ["Pour-Over Kettle", "Espresso Cup", "Chef Knife", "Serving Board", "Carafe"],
    "Wellness & Care": ["Botanical Balm", "Hand Wash", "Diffuser Oil", "Bath Soak", "Travel Kit"],
    "Lighting & Decor": ["Table Lamp", "Matte Sconce", "Brass Candleholder", "Glass Vase", "Wall Clock"],
    "Outdoor & Travel": ["Insulated Flask", "Weekender Duffel", "Packing Cube", "Camp Mug", "Rain Shell"],
    "Smart Accessories": ["MagSafe Stand", "Braided Cable", "Power Bank", "Track Tag", "Smart Plug"],
    "Textiles & Linen": ["Duvet Cover", "Waffle Towel", "Table Runner", "Napkin Set", "Bath Mat"],
    "Stationery & Print": ["Dot Grid Notebook", "Brass Pen", "Desk Calendar", "Archival Folio", "Sketch Pad"],
    "Fitness & Active": ["Grip Mat", "Recovery Roller", "Training Bottle", "Jump Rope", "Gym Tote"],
    "Beauty Essentials": ["Hydrating Serum", "Mineral Mist", "Lip Salve", "Cleansing Gel", "Clay Mask"],
    "Coffee & Tea": ["Single-Origin Roast", "Matcha Whisk", "Dripper Cone", "Tasting Glass", "Bean Canister"],
    "Audio Components": ["Studio Cable", "Isolation Pad", "Headphone Stand", "Pop Filter", "Boom Arm"],
    "Storage & Modular": ["Stacking Crate", "Steel Shelf", "Drawer Tray", "Wall Hook", "File Box"],
    "Eyewear & Optics": ["Acetate Frame", "Polarized Shade", "Lens Case", "Microfiber Kit", "Reading Glass"],
    "Watches & Time": ["Field Watch", "Chrono Watch", "Leather Strap", "Desk Timer", "Watch Roll"],
    "Books & Media": ["Design Monograph", "Architecture Issue", "Vinyl Sleeve", "Photo Zine", "Lookbook"],
    "Garden & Botanical": ["Terracotta Planter", "Watering Can", "Pruning Shear", "Plant Mister", "Seed Kit"],
    "Kids & Play": ["Wooden Block Set", "Organic Romper", "Story Book", "Balance Toy", "Canvas Tote"],
    "Limited Editions": ["Archive Piece", "Numbered Print", "Collab Capsule", "Collector Set", "Special Drop"],
}


@dataclass
class CSRMatrix:
    """Pure-NumPy CSR matrix with optional precomputed CSC index for fast column lookups."""

    data: np.ndarray
    indices: np.ndarray
    indptr: np.ndarray
    shape: tuple[int, int]
    row_ids: np.ndarray | None = None
    csc_data: np.ndarray | None = None
    csc_rows: np.ndarray | None = None
    csc_indptr: np.ndarray | None = None

    @classmethod
    def from_npz(cls, path: Path) -> "CSRMatrix":
        raw = np.load(path)
        data = raw["data"].astype(np.float32, copy=False)
        indices = raw["indices"].astype(np.int32, copy=False)
        indptr = raw["indptr"].astype(np.int64, copy=False)
        shape = (int(raw["shape"][0]), int(raw["shape"][1]))
        return cls(data=data, indices=indices, indptr=indptr, shape=shape)

    def build_row_ids(self) -> np.ndarray:
        if self.row_ids is None:
            counts = np.diff(self.indptr)
            self.row_ids = np.repeat(np.arange(self.shape[0], dtype=np.int32), counts)
        return self.row_ids

    def normalize_columns_and_index(self) -> "CSRMatrix":
        """L2-normalize columns and build CSC index for fast single-user Item-CF."""
        n_rows, n_cols = self.shape
        col_sq = np.bincount(
            self.indices,
            weights=self.data.astype(np.float64) ** 2,
            minlength=n_cols,
        )
        col_norms = np.sqrt(col_sq).astype(np.float32)
        safe_norms = np.where(col_norms > 0, col_norms, 1.0)
        norm_data = (self.data / safe_norms[self.indices]).astype(np.float32)

        row_ids = self.build_row_ids()
        order = np.argsort(self.indices, kind="mergesort")
        sorted_cols = self.indices[order]
        csc_rows = row_ids[order]
        csc_data = norm_data[order]

        col_counts = np.bincount(sorted_cols, minlength=n_cols)
        csc_indptr = np.zeros(n_cols + 1, dtype=np.int64)
        np.cumsum(col_counts, out=csc_indptr[1:])

        return CSRMatrix(
            data=norm_data,
            indices=self.indices,
            indptr=self.indptr,
            shape=self.shape,
            row_ids=row_ids,
            csc_data=csc_data,
            csc_rows=csc_rows,
            csc_indptr=csc_indptr,
        )


class LiveRecommendationEngine:
    """Real-time single-user recommendation engine powered by Retailrocket FE artifacts."""

    def __init__(self, root_dir: Path):
        self.root_dir = Path(root_dir)
        self.fe_dir = self.root_dir / "data" / "processed" / "fe"
        self.dash_dir = self.root_dir / "data" / "processed" / "dashboard"
        self.pandas_dir = self.root_dir / "data" / "processed" / "pandas"

        t0 = time.perf_counter()
        with open(self.fe_dir / "fe_artifacts.pkl", "rb") as f:
            art = pickle.load(f)

        self.user2idx: dict[int, int] = art["user2idx"]
        self.idx2user: dict[int, int] = art["idx2user"]
        self.item2idx: dict[int, int] = art["item2idx"]
        self.idx2item: dict[int, int] = art["idx2item"]
        self.train_user_history: dict[int, set[int]] = art["train_user_history"]
        self.pop_ranked_items: list[int] = [int(i) for i in art["pop_ranked_items"]]
        self.pop_rank: dict[int, int] = {it: r for r, it in enumerate(self.pop_ranked_items)}
        self.default_pop_rank = len(self.pop_ranked_items) + 1

        # Content matrix (n_items, n_features)
        self.content_matrix = CSRMatrix.from_npz(self.fe_dir / "item_content_matrix.npz")
        self.content_matrix.build_row_ids()
        self.n_items, self.n_content_dims = self.content_matrix.shape

        # Lazily loaded weight-scheme UI matrices
        self._cf_matrices: dict[str, CSRMatrix] = {}
        self._load_cf_scheme("W1")

        # Load item metadata & build storefront catalog
        self._build_catalog()
        self._load_demo_visitors()
        self.load_time_sec = round(time.perf_counter() - t0, 3)

    def _load_cf_scheme(self, scheme: str) -> CSRMatrix:
        if scheme not in WEIGHT_SCHEMES:
            scheme = "W1"
        if scheme not in self._cf_matrices:
            npz_path = self.fe_dir / f"ui_matrix_{scheme}.npz"
            raw_csr = CSRMatrix.from_npz(npz_path)
            self._cf_matrices[scheme] = raw_csr.normalize_columns_and_index()
        return self._cf_matrices[scheme]

    def _build_catalog(self) -> None:
        item_feat = pd.read_parquet(self.pandas_dir / "item_features.parquet")
        # Map candidate item_idx -> itemid
        cand_df = pd.DataFrame(
            {
                "item_idx": np.arange(self.n_items, dtype=np.int32),
                "itemid": [int(self.idx2item[i]) for i in range(self.n_items)],
            }
        )
        merged = cand_df.merge(item_feat, on="itemid", how="left")

        # Map root_categoryid -> department name deterministically
        valid_roots = sorted(
            int(r) for r in merged["root_categoryid"].dropna().unique().tolist()
        )
        self.root_to_dept: dict[int, str] = {}
        for idx, root_id in enumerate(valid_roots):
            self.root_to_dept[root_id] = DEPARTMENT_NAMES[idx % len(DEPARTMENT_NAMES)]

        self.departments: list[dict[str, Any]] = []
        root_counts = merged["root_categoryid"].value_counts()
        for root_id in valid_roots:
            self.departments.append(
                {
                    "root_categoryid": root_id,
                    "name": self.root_to_dept[root_id],
                    "item_count": int(root_counts.get(root_id, 0)),
                }
            )
        self.departments.sort(key=lambda d: -d["item_count"])

        # Add popularity rank for fast catalog sorting
        merged["pop_rank"] = merged["item_idx"].map(self.pop_rank).fillna(self.default_pop_rank).astype(np.int32)
        merged["available_flag"] = (merged["available"].fillna(0).astype(int) == 1)
        self.catalog_df = merged

        # Fast lookup arrays by item_idx
        self._itemid_arr = merged["itemid"].to_numpy(dtype=np.int64)
        self._cat_arr = merged["categoryid"].fillna(-1).to_numpy(dtype=np.int64)
        self._root_arr = merged["root_categoryid"].fillna(-1).to_numpy(dtype=np.int64)
        self._avail_arr = merged["available_flag"].to_numpy(dtype=bool)
        self._pop_arr = merged["pop_rank"].to_numpy(dtype=np.int32)

    def _load_demo_visitors(self) -> None:
        hist_path = self.dash_dir / "demo_train_history.parquet"
        if not hist_path.exists():
            self.demo_visitors: list[dict[str, Any]] = []
            self.demo_visitor_events: dict[int, list[dict[str, Any]]] = {}
            return

        df = pd.read_parquet(hist_path)
        summary = (
            df.groupby("visitorid")
            .agg(
                items=("itemid", "nunique"),
                views=("view_count", "sum"),
                carts=("addtocart_count", "sum"),
                txs=("transaction_count", "sum"),
                total=("total_events", "sum"),
            )
            .reset_index()
            .sort_values(["txs", "carts", "items"], ascending=False)
        )
        # Keep top 50 rich warm-start visitors for dropdown
        top_df = summary.head(50)
        self.demo_visitors = [
            {
                "visitorid": int(row.visitorid),
                "items": int(row.items),
                "views": int(row.views),
                "carts": int(row.carts),
                "txs": int(row.txs),
                "total": int(row.total),
            }
            for row in top_df.itertuples(index=False)
        ]

        top_vids = {v["visitorid"] for v in self.demo_visitors}
        sub = df[df["visitorid"].isin(top_vids)]
        self.demo_visitor_events = {}
        for vid, grp in sub.groupby("visitorid"):
            records = []
            for row in grp.itertuples(index=False):
                item_idx = self.item2idx.get(int(row.itemid))
                if item_idx is None:
                    continue
                records.append(
                    {
                        "item_idx": int(item_idx),
                        "itemid": int(row.itemid),
                        "view_count": int(row.view_count),
                        "addtocart_count": int(row.addtocart_count),
                        "transaction_count": int(row.transaction_count),
                    }
                )
            self.demo_visitor_events[int(vid)] = records

    def describe_item(self, item_idx: int) -> dict[str, Any]:
        """Return authentic Retailrocket metadata + deterministic storefront display info."""
        itemid = int(self._itemid_arr[item_idx])
        cat_id = int(self._cat_arr[item_idx])
        root_id = int(self._root_arr[item_idx])
        available = bool(self._avail_arr[item_idx])
        dept = self.root_to_dept.get(root_id, "General Catalog")

        h = int(hashlib.md5(f"shopping-yuk-{itemid}".encode("utf-8")).hexdigest()[:8], 16)
        adj = ADJECTIVES[h % len(ADJECTIVES)]
        nouns = NOUNS_BY_DEPT.get(dept, ["Edition Item", "Studio Object", "Core Piece"])
        noun = nouns[(h >> 5) % len(nouns)]
        series_code = f"SY-{itemid % 997:03d}"

        # Deterministic IDR price between Rp 89.000 and Rp 2.490.000
        price_steps = [
            89000, 129000, 149000, 189000, 229000, 279000, 349000,
            429000, 499000, 589000, 699000, 849000, 999000, 1290000,
            1590000, 1890000, 2190000, 2490000,
        ]
        price_idr = price_steps[(h >> 10) % len(price_steps)]

        # Subtle monochrome / architectural swatch seed for card visual
        visual_variant = (h >> 16) % 6

        return {
            "item_idx": int(item_idx),
            "itemid": itemid,
            "title": f"{adj} {noun}",
            "series": series_code,
            "department": dept,
            "categoryid": cat_id if cat_id >= 0 else None,
            "root_categoryid": root_id if root_id >= 0 else None,
            "available": available,
            "price_idr": price_idr,
            "pop_rank": int(self._pop_arr[item_idx]) if self._pop_arr[item_idx] < self.default_pop_rank else None,
            "visual_variant": visual_variant,
        }

    def browse_catalog(
        self,
        root_categoryid: int | None = None,
        query: str = "",
        available_only: bool = True,
        sort_by: str = "popular",
        page: int = 1,
        page_size: int = 12,
    ) -> dict[str, Any]:
        df = self.catalog_df
        mask = np.ones(len(df), dtype=bool)
        if available_only:
            mask &= self._avail_arr
        if root_categoryid is not None:
            mask &= self._root_arr == int(root_categoryid)

        q = query.strip()
        if q:
            if q.isdigit():
                q_int = int(q)
                mask &= (self._itemid_arr == q_int) | (self._cat_arr == q_int) | (
                    df["itemid"].astype(str).str.contains(q, regex=False).to_numpy()
                )
            else:
                # Match department name
                q_lower = q.lower()
                matched_roots = {
                    rid for rid, dname in self.root_to_dept.items() if q_lower in dname.lower()
                }
                if matched_roots:
                    mask &= np.isin(self._root_arr, list(matched_roots))
                else:
                    mask &= False

        sub = df.loc[mask]
        if sort_by == "popular":
            sub = sub.sort_values(["pop_rank", "available_flag", "item_idx"], ascending=[True, False, True])
        elif sort_by == "itemid":
            sub = sub.sort_values("itemid", ascending=True)

        total = int(len(sub))
        total_pages = max(1, (total + page_size - 1) // page_size)
        page = max(1, min(page, total_pages))
        start = (page - 1) * page_size
        slice_indices = sub["item_idx"].iloc[start : start + page_size].tolist()

        return {
            "items": [self.describe_item(int(idx)) for idx in slice_indices],
            "total": total,
            "page": page,
            "page_size": page_size,
            "total_pages": total_pages,
        }

    def build_user_vector(
        self,
        visitorid: int | None,
        session_events: list[dict[str, Any]],
        weight_scheme: str = "W1",
    ) -> tuple[dict[int, float], set[int]]:
        """Combine optional existing visitor train history with live session events."""
        weights = WEIGHT_SCHEMES.get(weight_scheme, WEIGHT_SCHEMES["W1"])
        counts_by_item: dict[int, list[int]] = {}
        seen_items: set[int] = set()

        # 1. Existing visitor's training history (if warm-start persona selected)
        if visitorid is not None and visitorid in self.demo_visitor_events:
            for rec in self.demo_visitor_events[visitorid]:
                idx = rec["item_idx"]
                seen_items.add(idx)
                counts_by_item[idx] = [
                    rec["view_count"],
                    rec["addtocart_count"],
                    rec["transaction_count"],
                ]
        elif visitorid is not None and visitorid in self.user2idx:
            u_idx = self.user2idx[visitorid]
            for idx in self.train_user_history.get(u_idx, set()):
                seen_items.add(int(idx))
                counts_by_item[int(idx)] = [1, 0, 0]

        # 2. Live session events
        for ev in session_events:
            idx = ev.get("item_idx")
            if idx is None and "itemid" in ev:
                idx = self.item2idx.get(int(ev["itemid"]))
            if idx is None:
                continue
            idx = int(idx)
            seen_items.add(idx)
            if idx not in counts_by_item:
                counts_by_item[idx] = [0, 0, 0]
            ev_type = ev.get("event", "view")
            if ev_type == "view":
                counts_by_item[idx][0] += 1
            elif ev_type == "addtocart":
                counts_by_item[idx][1] += 1
            elif ev_type == "transaction":
                counts_by_item[idx][2] += 1

        # 3. Compute log1p weighted implicit score per item (matching FE pipeline)
        user_vec: dict[int, float] = {}
        for idx, (v, c, t) in counts_by_item.items():
            raw = weights["view"] * v + weights["addtocart"] * c + weights["transaction"] * t
            if raw > 0:
                user_vec[idx] = float(np.log1p(raw))

        return user_vec, seen_items

    def _score_cf(
        self,
        user_vec: dict[int, float],
        seen_items: set[int],
        weight_scheme: str = "W1",
        normalize_scores: bool = True,
    ) -> dict[int, float]:
        if not user_vec:
            return {}
        mat = self._load_cf_scheme(weight_scheme)
        assert mat.csc_indptr is not None and mat.csc_rows is not None and mat.csc_data is not None

        # Step 1: u @ R_norm.T -> sparse neighbor user weights
        neighbor_weights: dict[int, float] = {}
        for item_idx, w in user_vec.items():
            c_start = int(mat.csc_indptr[item_idx])
            c_end = int(mat.csc_indptr[item_idx + 1])
            if c_start == c_end:
                continue
            rows = mat.csc_rows[c_start:c_end]
            vals = mat.csc_data[c_start:c_end] * np.float32(w)
            for r, v in zip(rows.tolist(), vals.tolist()):
                neighbor_weights[r] = neighbor_weights.get(r, 0.0) + v

        if not neighbor_weights:
            return {}

        # Cap extreme hub expansion gracefully for ultra-fast interactive latency
        if len(neighbor_weights) > 6000:
            top_neighbors = sorted(neighbor_weights.items(), key=lambda x: -x[1])[:6000]
        else:
            top_neighbors = list(neighbor_weights.items())

        # Step 2: neighbor_weights @ R_norm -> item scores
        item_idx_chunks = []
        val_chunks = []
        for u_idx, uw in top_neighbors:
            r_start = int(mat.indptr[u_idx])
            r_end = int(mat.indptr[u_idx + 1])
            if r_start == r_end:
                continue
            item_idx_chunks.append(mat.indices[r_start:r_end])
            val_chunks.append(mat.data[r_start:r_end] * np.float32(uw))

        if not item_idx_chunks:
            return {}

        all_items = np.concatenate(item_idx_chunks)
        all_vals = np.concatenate(val_chunks)
        scores = np.bincount(all_items, weights=all_vals, minlength=self.n_items)

        if seen_items:
            scores[list(seen_items)] = 0.0

        pos_idx = np.flatnonzero(scores > 0)
        if len(pos_idx) == 0:
            return {}

        pos_vals = scores[pos_idx]
        if len(pos_idx) > 1000:
            part = np.argpartition(pos_vals, -1000)[-1000:]
            pos_idx = pos_idx[part]
            pos_vals = pos_vals[part]

        if normalize_scores:
            max_v = float(pos_vals.max())
            if max_v > 0:
                pos_vals = pos_vals / max_v

        return dict(zip(pos_idx.tolist(), pos_vals.astype(float).tolist()))

    def _score_cbf(
        self,
        user_vec: dict[int, float],
        seen_items: set[int],
        top_n_candidates: int = 500,
        normalize_scores: bool = True,
    ) -> dict[int, float]:
        if not user_vec:
            return {}
        C = self.content_matrix
        assert C.row_ids is not None

        # User profile = weighted sum of item content rows, L2-normalized
        profile = np.zeros(self.n_content_dims, dtype=np.float32)
        for item_idx, w in user_vec.items():
            r_start = int(C.indptr[item_idx])
            r_end = int(C.indptr[item_idx + 1])
            if r_start == r_end:
                continue
            cols = C.indices[r_start:r_end]
            vals = C.data[r_start:r_end] * np.float32(w)
            profile[cols] += vals

        norm = float(np.linalg.norm(profile))
        if norm <= 0:
            return {}
        profile /= norm

        # Cosine similarity against all items: C @ profile
        prod = C.data * profile[C.indices]
        scores = np.bincount(C.row_ids, weights=prod, minlength=self.n_items)

        if seen_items:
            scores[list(seen_items)] = -1.0

        pos_idx = np.flatnonzero(scores > 0)
        if len(pos_idx) == 0:
            return {}

        if len(pos_idx) > top_n_candidates:
            pos_vals = scores[pos_idx]
            part = np.argpartition(pos_vals, -top_n_candidates)[-top_n_candidates:]
            top_idx = pos_idx[part]
            top_vals = pos_vals[part]
        else:
            top_idx = pos_idx
            top_vals = scores[pos_idx]

        if normalize_scores and len(top_vals) > 0:
            max_v = float(top_vals.max())
            if max_v > 0:
                top_vals = top_vals / max_v

        return dict(zip(top_idx.tolist(), top_vals.astype(float).tolist()))

    def recommend(
        self,
        visitorid: int | None = None,
        session_events: list[dict[str, Any]] | None = None,
        model: str = "hybrid",
        alpha: float = 0.3,
        weight_scheme: str = "W1",
        top_k: int = 8,
    ) -> dict[str, Any]:
        """Compute live Top-K recommendations with full score explainability."""
        t0 = time.perf_counter()
        session_events = session_events or []
        user_vec, seen_items = self.build_user_vector(visitorid, session_events, weight_scheme)

        cf_scores: dict[int, float] = {}
        cbf_scores: dict[int, float] = {}

        if model == "hybrid" and user_vec:
            cf_scores = self._score_cf(user_vec, seen_items, weight_scheme, normalize_scores=True)
            cbf_scores = self._score_cbf(user_vec, seen_items, top_n_candidates=500, normalize_scores=True)
            if alpha >= 1.0:
                candidates = set(cf_scores.keys())
            elif alpha <= 0.0:
                candidates = set(cbf_scores.keys())
            else:
                candidates = set(cf_scores.keys()) | set(cbf_scores.keys())
            combined = []
            for idx in candidates:
                s_cf = cf_scores.get(idx, 0.0)
                s_cbf = cbf_scores.get(idx, 0.0)
                s = alpha * s_cf + (1.0 - alpha) * s_cbf
                if s > 0:
                    combined.append((idx, s, s_cf, s_cbf))
            ranked = sorted(
                combined,
                key=lambda x: (-round(x[1], 6), self.pop_rank.get(x[0], self.default_pop_rank), x[0]),
            )[:top_k]
        elif model == "cf" and user_vec:
            cf_scores = self._score_cf(user_vec, seen_items, weight_scheme, normalize_scores=True)
            combined = [(idx, s, s, 0.0) for idx, s in cf_scores.items() if s > 0]
            ranked = sorted(
                combined,
                key=lambda x: (-round(x[1], 6), self.pop_rank.get(x[0], self.default_pop_rank), x[0]),
            )[:top_k]
        elif model == "cbf" and user_vec:
            cbf_scores = self._score_cbf(user_vec, seen_items, top_n_candidates=500, normalize_scores=True)
            combined = [(idx, s, 0.0, s) for idx, s in cbf_scores.items() if s > 0]
            ranked = sorted(
                combined,
                key=lambda x: (-round(x[1], 6), self.pop_rank.get(x[0], self.default_pop_rank), x[0]),
            )[:top_k]
        else:
            ranked = []

        recs = []
        existing = set()
        for rank_i, (idx, score, s_cf, s_cbf) in enumerate(ranked, start=1):
            existing.add(idx)
            info = self.describe_item(idx)
            info.update(
                {
                    "rank": rank_i,
                    "score": round(float(score), 4),
                    "cf_score": round(float(s_cf), 4),
                    "cbf_score": round(float(s_cbf), 4),
                    "source": model,
                    "is_fallback": False,
                }
            )
            recs.append(info)

        fallback_count = 0
        if len(recs) < top_k:
            for pop_idx in self.pop_ranked_items:
                if pop_idx not in seen_items and pop_idx not in existing:
                    existing.add(pop_idx)
                    fallback_count += 1
                    info = self.describe_item(pop_idx)
                    info.update(
                        {
                            "rank": len(recs) + 1,
                            "score": 0.0,
                            "cf_score": 0.0,
                            "cbf_score": 0.0,
                            "source": "popularity_fallback",
                            "is_fallback": True,
                        }
                    )
                    recs.append(info)
                    if len(recs) == top_k:
                        break

        latency_ms = round((time.perf_counter() - t0) * 1000, 1)
        return {
            "recommendations": recs,
            "meta": {
                "model": model,
                "alpha": alpha,
                "weight_scheme": weight_scheme,
                "active_profile_items": len(user_vec),
                "seen_items_count": len(seen_items),
                "fallback_count": fallback_count,
                "is_cold_start": len(user_vec) == 0,
                "latency_ms": latency_ms,
            },
        }

    def similar_items(self, item_idx: int, top_k: int = 4, weight_scheme: str = "W1") -> list[dict[str, Any]]:
        """Find items similar to a single item using Hybrid(alpha=0.3)."""
        res = self.recommend(
            visitorid=None,
            session_events=[{"item_idx": item_idx, "event": "view"}],
            model="hybrid",
            alpha=0.3,
            weight_scheme=weight_scheme,
            top_k=top_k,
        )
        return res["recommendations"]
