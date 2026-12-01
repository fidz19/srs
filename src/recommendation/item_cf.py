import numpy as np
from scipy import sparse
from sklearn.preprocessing import normalize


class ItemBasedCF:
    """Exact Sparse Item-Based Collaborative Filtering dengan Cosine Similarity."""

    def __init__(self, ui_matrix: sparse.csr_matrix, pop_fallback: list[int]):
        self.R = ui_matrix.tocsr().astype(np.float32)
        # Normalisasi L2 per kolom (item) -> S_item = R_norm.T @ R_norm
        self.R_norm = normalize(self.R, norm="l2", axis=0).tocsr().astype(np.float32)
        self.R_norm_T = self.R_norm.T.tocsr()
        self.pop_fallback = pop_fallback
        self.n_items = self.R.shape[1]

    def score_users(
        self,
        user_indices: list[int],
        seen_history: dict[int, set[int]],
        batch_size: int = 128,
        normalize_scores: bool = False,
    ) -> dict[int, dict[int, float]]:
        """Hitung skor CF untuk setiap item kandidat yang belum dilihat user."""
        user_scores = {}

        for start in range(0, len(user_indices), batch_size):
            batch_users = user_indices[start : start + batch_size]
            R_batch = self.R[batch_users]

            # (R_batch @ R_norm.T) @ R_norm == R_batch @ (R_norm.T @ R_norm)
            sim_scores = (R_batch @ self.R_norm_T) @ self.R_norm
            sim_scores = sim_scores.tocsr()

            for local_i, u_idx in enumerate(batch_users):
                row_start, row_end = sim_scores.indptr[local_i], sim_scores.indptr[local_i + 1]
                cols = sim_scores.indices[row_start:row_end]
                vals = sim_scores.data[row_start:row_end]

                seen = seen_history.get(u_idx, set())
                if len(cols) > 0:
                    mask = np.array([c not in seen and v > 0 for c, v in zip(cols, vals)], dtype=bool)
                    cols = cols[mask]
                    vals = vals[mask]

                if normalize_scores and len(vals) > 0:
                    max_v = float(vals.max())
                    if max_v > 0:
                        vals = vals / max_v

                user_scores[u_idx] = dict(zip(cols.tolist(), vals.astype(float).tolist()))

        return user_scores

    def recommend(
        self,
        user_indices: list[int],
        seen_history: dict[int, set[int]],
        top_k: int = 20,
        batch_size: int = 128,
    ) -> tuple[dict[int, list[int]], dict]:
        """Bangkitkan rekomendasi Top-K per user dengan fallback Popularity jika kandidat < K."""
        scored = self.score_users(user_indices, seen_history, batch_size=batch_size, normalize_scores=False)
        recs = {}
        fallback_users = 0

        for u_idx in user_indices:
            item_map = scored[u_idx]
            if item_map:
                # Urutkan skor tertinggi; tie-break deterministik berdasarkan item_idx
                ranked = sorted(item_map.items(), key=lambda x: (-x[1], x[0]))[:top_k]
                u_recs = [it for it, _ in ranked]
            else:
                u_recs = []

            if len(u_recs) < top_k:
                fallback_users += 1
                seen = seen_history.get(u_idx, set())
                existing = set(u_recs)
                for pop_item in self.pop_fallback:
                    if pop_item not in seen and pop_item not in existing:
                        u_recs.append(pop_item)
                        existing.add(pop_item)
                        if len(u_recs) == top_k:
                            break

            recs[u_idx] = u_recs

        meta = {
            "total_users": len(user_indices),
            "users_needing_fallback": fallback_users,
            "fallback_rate_pct": round(fallback_users / max(len(user_indices), 1) * 100, 2),
        }
        return recs, meta
