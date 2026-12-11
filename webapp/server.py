from __future__ import annotations

import sys
from contextlib import asynccontextmanager
from pathlib import Path

import uvicorn
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import FileResponse, JSONResponse
from starlette.routing import Mount, Route
from starlette.staticfiles import StaticFiles

ROOT_DIR = Path(__file__).resolve().parents[1]
SRC_DIR = ROOT_DIR / "src"
STATIC_DIR = Path(__file__).resolve().parent / "static"

if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from recommendation.live_simulator import LiveRecommendationEngine, WEIGHT_SCHEMES  # noqa: E402

engine: LiveRecommendationEngine | None = None


def get_engine() -> LiveRecommendationEngine:
    global engine
    if engine is None:
        engine = LiveRecommendationEngine(ROOT_DIR)
    return engine


@asynccontextmanager
async def lifespan(app: Starlette):
    get_engine()
    yield


async def index(request: Request):
    return FileResponse(STATIC_DIR / "index.html")


async def api_bootstrap(request: Request):
    eng = get_engine()
    return JSONResponse(
        {
            "brand": "SHOPPING-YUK",
            "load_time_sec": eng.load_time_sec,
            "stats": {
                "catalog_items": eng.n_items,
                "departments": len(eng.departments),
                "content_dims": eng.n_content_dims,
                "train_users": len(eng.user2idx),
            },
            "locked_config": {
                "model": "hybrid",
                "alpha": 0.3,
                "weight_scheme": "W1",
            },
            "weight_schemes": WEIGHT_SCHEMES,
            "departments": eng.departments,
            "demo_visitors": eng.demo_visitors,
        }
    )


async def api_catalog(request: Request):
    eng = get_engine()
    qp = request.query_params
    root_cat = qp.get("root_categoryid")
    root_cat_int = int(root_cat) if root_cat and root_cat.lstrip("-").isdigit() else None
    q = qp.get("q", "")
    available_only = qp.get("available_only", "true").lower() == "true"
    sort_by = qp.get("sort_by", "popular")
    page = int(qp.get("page", "1"))
    page_size = max(4, min(24, int(qp.get("page_size", "12"))))

    result = eng.browse_catalog(
        root_categoryid=root_cat_int,
        query=q,
        available_only=available_only,
        sort_by=sort_by,
        page=page,
        page_size=page_size,
    )
    return JSONResponse(result)


async def api_item_detail(request: Request):
    eng = get_engine()
    item_idx = int(request.path_params["item_idx"])
    if item_idx < 0 or item_idx >= eng.n_items:
        return JSONResponse({"error": "Item not found"}, status_code=404)
    weight_scheme = request.query_params.get("weight_scheme", "W1")
    item = eng.describe_item(item_idx)
    similar = eng.similar_items(item_idx, top_k=4, weight_scheme=weight_scheme)
    return JSONResponse({"item": item, "similar": similar})


async def api_visitor_history(request: Request):
    eng = get_engine()
    vid = int(request.path_params["visitorid"])
    raw_events = eng.demo_visitor_events.get(vid, [])
    # Sort by strongest engagement first, return top 12 for quick inspection
    sorted_ev = sorted(
        raw_events,
        key=lambda r: (r["transaction_count"], r["addtocart_count"], r["view_count"]),
        reverse=True,
    )[:12]
    items = []
    for rec in sorted_ev:
        info = eng.describe_item(rec["item_idx"])
        info.update(
            {
                "view_count": rec["view_count"],
                "addtocart_count": rec["addtocart_count"],
                "transaction_count": rec["transaction_count"],
            }
        )
        items.append(info)
    return JSONResponse({"visitorid": vid, "total_history_items": len(raw_events), "items": items})


async def api_recommend(request: Request):
    eng = get_engine()
    body = await request.json()
    visitorid = body.get("visitorid")
    if visitorid is not None:
        visitorid = int(visitorid)
    session_events = body.get("session_events", [])
    model = str(body.get("model", "hybrid")).lower()
    alpha = float(body.get("alpha", 0.3))
    alpha = max(0.0, min(1.0, alpha))
    weight_scheme = str(body.get("weight_scheme", "W1"))
    top_k = max(4, min(16, int(body.get("top_k", 8))))

    result = eng.recommend(
        visitorid=visitorid,
        session_events=session_events,
        model=model,
        alpha=alpha,
        weight_scheme=weight_scheme,
        top_k=top_k,
    )
    return JSONResponse(result)


routes = [
    Route("/", index),
    Route("/api/bootstrap", api_bootstrap),
    Route("/api/catalog", api_catalog),
    Route("/api/item/{item_idx:int}", api_item_detail),
    Route("/api/visitor/{visitorid:int}/history", api_visitor_history),
    Route("/api/recommend", api_recommend, methods=["POST"]),
    Mount("/static", app=StaticFiles(directory=str(STATIC_DIR)), name="static"),
]

app = Starlette(debug=False, routes=routes, lifespan=lifespan)


if __name__ == "__main__":
    uvicorn.run("webapp.server:app", host="127.0.0.1", port=8000, reload=False)
