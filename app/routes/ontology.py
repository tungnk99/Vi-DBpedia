"""
Route: /ontology – Ontology browser
"""
import os
from fastapi import APIRouter, Request, Query
from fastapi.responses import HTMLResponse, JSONResponse

router = APIRouter(prefix="/ontology", tags=["Ontology"])


def _graph_enabled() -> bool:
    return os.getenv("ONTOLOGY_GRAPH_ENABLED", "").lower() in {"1", "true", "yes", "on"}


@router.get("", response_class=HTMLResponse)
async def ontology_home(
    request: Request,
    q: str = Query(default="", description="Từ khóa class"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=10, le=200),
):
    gs = request.app.state.graph_service
    templates = request.app.state.templates
    keyword = q.strip()
    total_classes = gs.get_ontology_class_count(keyword=keyword or None)
    total_pages = max(1, (total_classes + page_size - 1) // page_size)
    if page > total_pages:
        page = total_pages
    offset = (page - 1) * page_size
    classes = gs.get_ontology_classes(limit=page_size, offset=offset, keyword=keyword or None)
    total_predicates = gs.get_ontology_predicate_count(keyword=keyword or None)
    predicates = gs.get_ontology_predicates(limit=120, offset=0, keyword=keyword or None)

    return templates.TemplateResponse("ontology.html", {
        "request": request,
        "title": "Ontology Browser – VI-DBPedia",
        "classes": classes,
        "predicates": predicates,
        "query": q,
        "page": page,
        "page_size": page_size,
        "total_pages": total_pages,
        "total_classes": total_classes,
        "total_predicates": total_predicates,
        "selected": None,
        "ontology_graph_enabled": _graph_enabled(),
    })


@router.get("/class", response_class=HTMLResponse)
async def ontology_class(
    request: Request,
    uri: str = Query(..., description="Class URI"),
    q: str = Query(default="", description="Từ khóa class"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=10, le=200),
):
    gs = request.app.state.graph_service
    templates = request.app.state.templates
    keyword = q.strip()
    total_classes = gs.get_ontology_class_count(keyword=keyword or None)
    total_pages = max(1, (total_classes + page_size - 1) // page_size)
    if page > total_pages:
        page = total_pages
    offset = (page - 1) * page_size
    classes = gs.get_ontology_classes(limit=page_size, offset=offset, keyword=keyword or None)
    total_predicates = gs.get_ontology_predicate_count(keyword=keyword or None)
    predicates = gs.get_ontology_predicates(limit=120, offset=0, keyword=keyword or None)
    selected = gs.get_ontology_class_detail(uri)
    return templates.TemplateResponse("ontology.html", {
        "request": request,
        "title": "Ontology Class – VI-DBPedia",
        "classes": classes,
        "predicates": predicates,
        "query": q,
        "page": page,
        "page_size": page_size,
        "total_pages": total_pages,
        "total_classes": total_classes,
        "total_predicates": total_predicates,
        "selected": selected,
        "ontology_graph_enabled": _graph_enabled(),
    })


@router.get("/graph")
async def ontology_graph(
    request: Request,
    limit: int = Query(default=120, ge=20, le=500),
    mode: str = Query(default="hierarchy", pattern="^(hierarchy|schema|all)$"),
    relation: str = Query(
        default="all",
        pattern="^(all|rdfs:subClassOf|rdfs:domain|rdfs:range|owl:equivalentClass)$",
    ),
):
    if not _graph_enabled():
        return JSONResponse(
            {
                "error": "Ontology graph visualization is disabled (set ONTOLOGY_GRAPH_ENABLED=1 to enable).",
                "nodes": [],
                "edges": [],
            },
            status_code=503,
        )
    gs = request.app.state.graph_service
    data = gs.get_ontology_graph(limit_nodes=limit, mode=mode, relation=relation)
    return JSONResponse(data)


@router.get("/expand")
async def ontology_expand(
    request: Request,
    uri: str = Query(..., description="Class URI to expand"),
    limit: int = Query(default=120, ge=20, le=500),
):
    if not _graph_enabled():
        return JSONResponse(
            {"error": "Ontology graph visualization is disabled.", "nodes": [], "edges": []},
            status_code=503,
        )
    gs = request.app.state.graph_service
    data = gs.get_ontology_neighborhood(class_uri=uri, limit_nodes=limit)
    return JSONResponse(data)

