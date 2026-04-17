"""
Route: /search – Tìm kiếm entity tiếng Việt
"""
from fastapi import APIRouter, Request, Query
from fastapi.responses import HTMLResponse, JSONResponse

router = APIRouter(tags=["Search"])


@router.get("/search", response_class=HTMLResponse)
async def search(
    request: Request,
    q: str = Query(default="", description="Từ khoá tìm kiếm"),
    fmt: str = Query(default="html", description="html | json"),
):
    """Tìm kiếm entity theo tên tiếng Việt."""
    gs        = request.app.state.graph_service
    templates = request.app.state.templates

    results = gs.search(q, limit=30) if q.strip() else []
    suggestions = gs.get_search_suggestions(prefix="", limit=8)

    if fmt == "json":
        return JSONResponse({"query": q, "count": len(results), "results": results})

    return templates.TemplateResponse("search.html", {
        "request": request,
        "query":   q,
        "results": results,
        "suggestions": suggestions,
        "title":   f"Tìm kiếm: {q} – VI-DBPedia" if q else "Tìm kiếm – VI-DBPedia",
    })


@router.get("/search/suggest")
async def suggest(
    request: Request,
    q: str = Query(default="", description="Prefix for search suggestions"),
    limit: int = Query(default=8, ge=3, le=20),
):
    gs = request.app.state.graph_service
    items = gs.get_search_suggestions(prefix=q, limit=limit)
    return JSONResponse({"query": q, "count": len(items), "suggestions": items})
