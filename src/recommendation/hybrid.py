from recommendation.item_cf import ItemBasedCF
from recommendation.content_based import ContentBasedRecommender


class HybridRecommender:
    """Weighted Hybrid Recommender menggabungkan skor ternormalisasi Item-CF dan CBF."""

    def __init__(
        self,
        cf_model: ItemBasedCF,
        cbf_model: ContentBasedRecommender,
        pop_fallback: list[int],
        cbf_top_n_candidates: int = 500,
    ):
        self.cf_model = cf_model
        self.cbf_model = cbf_model
        self.pop_fallback = pop_fallback
        self.cbf_top_n_candidates = cbf_top_n_candidates
        self.pop_rank = {item_idx: rank for rank, item_idx in enumerate(pop_fallback)}
        self.default_rank = len(pop_fallback) + 1

    def precompute_component_scores(
        self,
        user_indices: list[int],
        seen_history: dict[int, set[int]],
    ) -> tuple[dict[int, dict[int, float]], dict[int, dict[int, float]]]:
        """Hitung skor ternormalisasi [0, 1] per user sekali saja agar tuning alpha instan."""
        cf_scores = self.cf_model.score_users(
            user_indices, seen_history, normalize_scores=True
        )
        cbf_scores = self.cbf_model.score_users(
            user_indices,
            seen_history,
            top_n_candidates=self.cbf_top_n_candidates,
            normalize_scores=True,
        )
        return cf_scores, cbf_scores

    def recommend_from_precomputed(
        self,
        user_indices: list[int],
        seen_history: dict[int, set[int]],
        cf_scores: dict[int, dict[int, float]],
        cbf_scores: dict[int, dict[int, float]],
        alpha: float = 0.7,
        top_k: int = 20,
    ) -> tuple[dict[int, list[int]], dict]:
        """Gabungkan skor S_hybrid = alpha * S_CF + (1 - alpha) * S_CBF."""
        recs = {}
        fallback_users = 0

        for u_idx in user_indices:
            cf_map = cf_scores.get(u_idx, {})
            cbf_map = cbf_scores.get(u_idx, {})

            if alpha == 1.0:
                candidate_items = cf_map.keys()
            elif alpha == 0.0:
                candidate_items = cbf_map.keys()
            else:
                candidate_items = set(cf_map.keys()) | set(cbf_map.keys())

            combined = []
            for item_idx in candidate_items:
                s_cf = cf_map.get(item_idx, 0.0)
                s_cbf = cbf_map.get(item_idx, 0.0)
                score = alpha * s_cf + (1.0 - alpha) * s_cbf
                if score > 0:
                    combined.append((item_idx, score))

            if combined:
                ranked = sorted(
                    combined,
                    key=lambda x: (-round(x[1], 6), self.pop_rank.get(x[0], self.default_rank), x[0]),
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
            "alpha": alpha,
            "total_users": len(user_indices),
            "users_needing_fallback": fallback_users,
            "fallback_rate_pct": round(fallback_users / max(len(user_indices), 1) * 100, 2),
        }
        return recs, meta

    def recommend(
        self,
        user_indices: list[int],
        seen_history: dict[int, set[int]],
        alpha: float = 0.7,
        top_k: int = 20,
    ) -> tuple[dict[int, list[int]], dict]:
        cf_scores, cbf_scores = self.precompute_component_scores(user_indices, seen_history)
        return self.recommend_from_precomputed(
            user_indices, seen_history, cf_scores, cbf_scores, alpha=alpha, top_k=top_k
        )
