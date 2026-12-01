import numpy as np
from scipy import sparse
from sklearn.preprocessing import normalize


class ContentBasedRecommender:
    """Content-Based Filtering berbasis profil interaksi user dan hierarki kategori item."""

    def __init__(
        self,
        ui_matrix: sparse.csr_matrix,
        item_content_matrix: sparse.csr_matrix,
        pop_fallback: list[int],
    ):
        self.R = ui_matrix.tocsr().astype(np.float32)
        self.item_content = item_content_matrix.tocsr().astype(np.float32)
        self.item_content_T = self.item_content.T.tocsr()
        self.pop_fallback = pop_fallback
        self.n_items = self.item_content.shape[0]

    def score_users(
        self,
        user_indices: list[int],
        seen_history: dict[int, set[int]],
        top_n_candidates: int = 500,
        batch_size: int = 64,
        normalize_scores: bool = False,
    ) -> dict[int, dict[int, float]]:
        """Hitung skor cosine similarity CBF (ambil Top-N kandidat tertinggi per user)."""
        user_scores = {}

        for start in range(0, len(user_indices), batch_size):
            batch_users = user_indices[start : start + batch_size]
            # Profil user = kombinasi linear vektor konten item yang pernah berinteraksi
            user_profiles = self.R[batch_users] @ self.item_content
            user_profiles = normalize(user_profiles, norm="l2", axis=1)

            # Skor kemiripan terhadap seluruh item kandidat (dense per batch kecil: ~50 MB)
            sim_dense = (user_profiles @ self.item_content_T).toarray()

            for local_i, u_idx in enumerate(batch_users):
                row_scores = sim_dense[local_i]

                # Mask item yang sudah pernah dilihat di training
                seen = seen_history.get(u_idx, set())
                if seen:
                    row_scores[list(seen)] = -1.0

                pos_idx = np.flatnonzero(row_scores > 0)
                if len(pos_idx) == 0:
                    user_scores[u_idx] = {}
                    continue

                if len(pos_idx) > top_n_candidates:
                    pos_vals = row_scores[pos_idx]
                    part = np.argpartition(pos_vals, -top_n_candidates)[-top_n_candidates:]
                    top_idx = pos_idx[part]
                    top_vals = pos_vals[part]
                else:
                    top_idx = pos_idx
                    top_vals = row_scores[pos_idx]

                if normalize_scores and len(top_vals) > 0:
                    max_v = float(top_vals.max())
                    if max_v > 0:
                        top_vals = top_vals / max_v

                user_scores[u_idx] = dict(zip(top_idx.tolist(), top_vals.astype(float).tolist()))

        return user_scores

    def recommend(
        self,
        user_indices: list[int],
        seen_history: dict[int, set[int]],
        top_k: int = 20,
        batch_size: int = 64,
    ) -> tuple[dict[int, list[int]], dict]:
        """Bangkitkan rekomendasi Top-K per user dengan tie-break deterministik & fallback Popularity."""
        # Ambil cukup kandidat agar tie-break adil & konsisten
        scored = self.score_users(
            user_indices,
            seen_history,
            top_n_candidates=max(500, top_k * 5),
            batch_size=batch_size,
            normalize_scores=False,
        )
        recs = {}
        fallback_users = 0

        # Siapkan peta rank popularitas untuk tie-break item berkategori identik
        pop_rank = {item_idx: rank for rank, item_idx in enumerate(self.pop_fallback)}
        default_rank = len(self.pop_fallback) + 1

        for u_idx in user_indices:
            item_map = scored[u_idx]
            if item_map:
                # Jika skor kemiripan kategori sama persis, prioritaskan item yang lebih populer di train
                ranked = sorted(
                    item_map.items(),
                    key=lambda x: (-round(x[1], 6), pop_rank.get(x[0], default_rank), x[0]),
                )[:top_k]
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
