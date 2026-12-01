import numpy as np


def precision_at_k(recommended: list[int], relevant: set[int], k: int) -> float:
    if k <= 0:
        return 0.0
    top_k = recommended[:k]
    hits = sum(1 for item in top_k if item in relevant)
    return hits / k


def recall_at_k(recommended: list[int], relevant: set[int], k: int) -> float:
    if not relevant or k <= 0:
        return 0.0
    top_k = recommended[:k]
    hits = sum(1 for item in top_k if item in relevant)
    return hits / len(relevant)


def ndcg_at_k(recommended: list[int], relevant: set[int], k: int) -> float:
    if not relevant or k <= 0:
        return 0.0
    top_k = recommended[:k]
    dcg = sum(
        1.0 / np.log2(rank + 2)
        for rank, item in enumerate(top_k)
        if item in relevant
    )
    ideal_hits = min(len(relevant), k)
    idcg = sum(1.0 / np.log2(rank + 2) for rank in range(ideal_hits))
    return float(dcg / idcg) if idcg > 0 else 0.0


def ap_at_k(recommended: list[int], relevant: set[int], k: int) -> float:
    if not relevant or k <= 0:
        return 0.0
    top_k = recommended[:k]
    hits = 0
    score = 0.0
    for rank, item in enumerate(top_k, start=1):
        if item in relevant:
            hits += 1
            score += hits / rank
    return score / min(len(relevant), k)


def evaluate_recommendations(
    recs_by_user: dict[int, list[int]],
    ground_truth: dict[int, set[int]],
    catalog_size: int,
    ks: tuple[int, ...] = (5, 10, 20),
) -> dict:
    """Evaluasi agregasi mean & std per pengguna + catalog coverage."""
    users = [u for u, rel in ground_truth.items() if len(rel) > 0]
    results = {"n_evaluated_users": len(users), "metrics": {}}

    for k in ks:
        precs, recs, ndcgs, aps = [], [], [], []
        unique_rec_items = set()

        for u in users:
            rec_list = recs_by_user.get(u, [])
            rel_set = ground_truth[u]
            unique_rec_items.update(rec_list[:k])

            precs.append(precision_at_k(rec_list, rel_set, k))
            recs.append(recall_at_k(rec_list, rel_set, k))
            ndcgs.append(ndcg_at_k(rec_list, rel_set, k))
            aps.append(ap_at_k(rec_list, rel_set, k))

        results["metrics"][f"@{k}"] = {
            "precision_mean": round(float(np.mean(precs)), 6),
            "precision_std": round(float(np.std(precs)), 6),
            "recall_mean": round(float(np.mean(recs)), 6),
            "recall_std": round(float(np.std(recs)), 6),
            "ndcg_mean": round(float(np.mean(ndcgs)), 6),
            "ndcg_std": round(float(np.std(ndcgs)), 6),
            "map_mean": round(float(np.mean(aps)), 6),
            "map_std": round(float(np.std(aps)), 6),
            "catalog_coverage": round(len(unique_rec_items) / catalog_size, 6) if catalog_size > 0 else 0.0,
            "unique_items_recommended": len(unique_rec_items),
        }

    return results
