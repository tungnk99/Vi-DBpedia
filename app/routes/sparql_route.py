"""
Route: /sparql – SPARQL endpoint + YASGUI giao diện
"""
from fastapi import APIRouter, Request, Form
from fastapi.responses import HTMLResponse, JSONResponse, Response
from typing import Optional

router = APIRouter(tags=["SPARQL"])

DEFAULT_QUERY = """PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX dbo:  <http://dbpedia.org/ontology/>
PREFIX vidb: <http://vi.dbpedia.org/resource/>

SELECT ?entity ?label ?type WHERE {
  ?entity rdfs:label ?label ;
          a ?type .
  FILTER(lang(?label) = "vi")
}
LIMIT 20"""


@router.get("/sparql", response_class=HTMLResponse)
async def sparql_ui(request: Request, query: Optional[str] = None):
    """SPARQL endpoint UI (YASGUI-style)."""
    templates = request.app.state.templates
    gs = request.app.state.graph_service

    effective_query = query or DEFAULT_QUERY
    result = gs.sparql_query(effective_query) if query else None

    return templates.TemplateResponse("sparql.html", {
        "request":       request,
        "title":         "SPARQL Endpoint – VI-DBPedia",
        "default_query": effective_query,
        "results":       result,
        "error":         result.get("error") if result else None,
        "selected_fmt":  "html",
    })


@router.post("/sparql", response_class=HTMLResponse)
async def sparql_query(
    request: Request,
    query: Optional[str] = Form(default=None),
    fmt:   Optional[str] = Form(default="html"),
):
    """Thực thi SPARQL query qua POST form."""
    gs        = request.app.state.graph_service
    templates = request.app.state.templates

    if not query:
        query = DEFAULT_QUERY

    result = gs.sparql_query(query)

    # JSON response (tabular)
    if fmt == "json":
        return JSONResponse({
            "vars":    result["vars"],
            "results": {"bindings": result["results"]},
            "error":   result["error"],
        })

    # RDF family response (for CONSTRUCT/DESCRIBE queries)
    if fmt in {"turtle", "jsonld", "rdf", "xml"}:
        try:
            raw_result = gs.graph.query(query)
            graph_result = getattr(raw_result, "graph", None)
            if graph_result is None:
                return templates.TemplateResponse("sparql.html", {
                    "request":       request,
                    "title":         "SPARQL Endpoint – VI-DBPedia",
                    "default_query": query,
                    "results":       result,
                    "error":         "Định dạng Turtle/JSON-LD/RDF/XML chỉ áp dụng cho query dạng CONSTRUCT hoặc DESCRIBE.",
                    "selected_fmt":  fmt,
                })

            if fmt == "turtle":
                payload = graph_result.serialize(format="turtle")
                return Response(content=payload, media_type="text/turtle")
            if fmt == "jsonld":
                payload = graph_result.serialize(format="json-ld")
                return Response(content=payload, media_type="application/ld+json")
            if fmt == "rdf":
                payload = graph_result.serialize(format="nt")
                return Response(content=payload, media_type="application/n-triples")

            payload = graph_result.serialize(format="xml")
            return Response(content=payload, media_type="application/rdf+xml")
        except Exception as e:
            return templates.TemplateResponse("sparql.html", {
                "request":       request,
                "title":         "SPARQL Endpoint – VI-DBPedia",
                "default_query": query,
                "results":       result,
                "error":         f"Không thể serialize kết quả theo định dạng đã chọn: {e}",
                "selected_fmt":  fmt,
            })

    return templates.TemplateResponse("sparql.html", {
        "request":       request,
        "title":         "SPARQL Endpoint – VI-DBPedia",
        "default_query": query,
        "results":       result,
        "error":         result.get("error"),
        "selected_fmt":  fmt or "html",
    })


@router.get("/sparql/api")
async def sparql_api(request: Request, query: str, fmt: str = "json"):
    """SPARQL API endpoint (GET): JSON table hoặc RDF serialization."""
    gs = request.app.state.graph_service
    fmt = (fmt or "json").lower()

    if fmt in {"json", "html"}:
        result = gs.sparql_query(query)
        return JSONResponse({
            "vars":    result["vars"],
            "results": {"bindings": result["results"]},
            "error":   result["error"],
        })

    if fmt in {"turtle", "jsonld", "rdf", "xml"}:
        try:
            raw_result = gs.graph.query(query)
            graph_result = getattr(raw_result, "graph", None)
            if graph_result is None:
                return JSONResponse(
                    {"error": "Định dạng Turtle/JSON-LD/RDF/XML chỉ áp dụng cho query dạng CONSTRUCT hoặc DESCRIBE."},
                    status_code=400,
                )

            if fmt == "turtle":
                payload = graph_result.serialize(format="turtle")
                return Response(content=payload, media_type="text/turtle")
            if fmt == "jsonld":
                payload = graph_result.serialize(format="json-ld")
                return Response(content=payload, media_type="application/ld+json")
            if fmt == "rdf":
                payload = graph_result.serialize(format="nt")
                return Response(content=payload, media_type="application/n-triples")

            payload = graph_result.serialize(format="xml")
            return Response(content=payload, media_type="application/rdf+xml")
        except Exception as e:
            return JSONResponse({"error": str(e)}, status_code=400)

    return JSONResponse({"error": f"Unsupported fmt: {fmt}"}, status_code=400)
