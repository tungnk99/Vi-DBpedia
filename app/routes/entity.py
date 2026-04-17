"""
Route: /resource/{name} – Entity page với content negotiation
"""
from fastapi import APIRouter, Request, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse, Response
from urllib.parse import unquote
import json

from app.uri_policy import canonical_resource_url, link_canonical_header

router = APIRouter(prefix="/resource", tags=["Entity"])


def _negotiate(accept: str) -> str:
    """Content negotiation đơn giản."""
    accept = accept.lower()
    if "text/html" in accept:
        return "html"
    if "application/n-triples" in accept:
        return "rdf"
    if "application/rdf+xml" in accept or "application/xml" in accept:
        return "xml"
    if "text/turtle" in accept:
        return "turtle"
    if "application/ld+json" in accept or "application/json" in accept:
        return "json"
    return "html"


@router.get("/{name}", response_class=HTMLResponse)
async def entity_page(request: Request, name: str):
    """Trang chi tiết entity – hỗ trợ HTML, Turtle, JSON-LD."""
    name     = unquote(name)
    gs       = request.app.state.graph_service
    templates = request.app.state.templates

    fmt_query = (request.query_params.get("fmt") or "").strip().lower()
    if fmt_query in {"html", "turtle", "json", "jsonld", "rdf", "xml"}:
        fmt = "json" if fmt_query == "jsonld" else fmt_query
    else:
        accept = request.headers.get("accept", "text/html")
        fmt = _negotiate(accept)

    entity = gs.get_entity(name)
    if entity is None:
        if fmt == "html":
            raise HTTPException(status_code=404, detail=f"Không tìm thấy '{name}'")
        return JSONResponse({"error": "Not found"}, status_code=404)

    # ── HTML ──────────────────────────────
    if fmt == "html":
        headers: dict[str, str] = {}
        link_h = link_canonical_header(name)
        if link_h:
            headers["Link"] = link_h
        return templates.TemplateResponse(
            "entity.html",
            {
                "request": request,
                "entity": entity,
                "title": f"{entity['label_vi']} – VI-DBPedia",
            },
            headers=headers or None,
        )

    if fmt in {"turtle", "rdf", "xml"}:
        from rdflib import URIRef
        from rdflib import Graph
        uri = URIRef(entity["uri"])
        g2 = Graph()
        if gs.is_remote:
            construct_q = f"CONSTRUCT {{ <{uri}> ?p ?o }} WHERE {{ <{uri}> ?p ?o }}"
            for t in gs.graph.query(construct_q):
                g2.add(t)
        else:
            subg = gs.graph.triples((uri, None, None))
            for t in subg:
                g2.add(t)

        if fmt == "turtle":
            payload = g2.serialize(format="turtle")
            return Response(content=payload, media_type="text/turtle")
        if fmt == "rdf":
            payload = g2.serialize(format="nt")
            return Response(content=payload, media_type="application/n-triples")

        payload = g2.serialize(format="xml")
        return Response(content=payload, media_type="application/rdf+xml")

    # ── JSON-LD ───────────────────────────
    canonical_id = canonical_resource_url(name)
    ld = {
        "@context": {
            "vi": "http://vi.dbpedia.org/resource/",
            "rdfs": "http://www.w3.org/2000/01/rdf-schema#",
        },
        "@id": canonical_id or entity["uri"],
        "rdfs:label": entity["label_vi"],
        "rdfs:comment": entity["comment_vi"] or "",
        "types": [t["label"] for t in entity["types"]],
        "sameAs": entity["same_as"],
    }
    return JSONResponse(ld)
