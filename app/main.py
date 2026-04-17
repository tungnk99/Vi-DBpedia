"""
VI-DBPedia – Vietnamese DBPedia
FastAPI application chính
"""
from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse
from contextlib import asynccontextmanager
import logging
import os
from pathlib import Path

from dotenv import load_dotenv

from app.services.graph import GraphService
from app.routes import entity, search, sparql_route, ontology

PROJECT_ROOT = str(Path(__file__).resolve().parent.parent)
load_dotenv(os.path.join(PROJECT_ROOT, ".env"))

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

# ── Khởi tạo graph service singleton ──────────────────────────
graph_service = GraphService()

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Load RDF graph khi khởi động."""
    base_dir = PROJECT_ROOT
    sources_raw = os.getenv("RDF_DATA_SOURCES", "").strip()

    if sources_raw:
        paths: list[str] = []
        for part in sources_raw.split(","):
            part = part.strip()
            if not part:
                continue
            p = part if os.path.isabs(part) else os.path.join(base_dir, part.replace("/", os.sep))
            paths.append(os.path.normpath(p))
        logger.info("📎 RDF_DATA_SOURCES: nạp %s file (cấu hình tường minh)", len(paths))
        graph_service.load_files(paths)
        load_label = "RDF_DATA_SOURCES"
    else:
        override = os.getenv("RDF_DATA_DIR", "").strip()
        if override:
            data_dir = (
                os.path.normpath(override)
                if os.path.isabs(override)
                else os.path.normpath(os.path.join(base_dir, override.replace("/", os.sep)))
            )
            logger.info("📁 RDF_DATA_DIR: %s", data_dir)
        else:
            data_final = os.path.join(base_dir, "data_final")
            data_orig = os.path.join(base_dir, "data")
            if os.path.exists(data_final) and any(os.scandir(data_final)):
                data_dir = data_final
                logger.info("🚀 Đang sử dụng bản dữ liệu final (data_final)")
            else:
                data_dir = data_orig
                logger.info("📚 Đang sử dụng bản dữ liệu trong data/")
        graph_service.load_directory(data_dir)
        load_label = data_dir

    stats = graph_service.get_stats()
    logger.info("✅ Sẵn sàng với %s triples (%s)", f"{stats['total_triples']:,}", load_label)
    yield
    logger.info("🛑 VI-DBPedia đang tắt...")

# ── FastAPI app ────────────────────────────────────────────────
app = FastAPI(
    title="VI-DBPedia – Vietnamese Linked Data",
    description="Cơ sở tri thức tiếng Việt dựa trên chuẩn Linked Data / RDF",
    version="1.0.0",
    lifespan=lifespan,
)

# ── Static files & templates ───────────────────────────────────
BASE_DIR = PROJECT_ROOT
app.mount("/static", StaticFiles(directory=os.path.join(BASE_DIR, "static")), name="static")
templates = Jinja2Templates(directory=os.path.join(BASE_DIR, "app", "templates"))

# ── Pass graph_service vào routes ─────────────────────────────
app.state.graph_service = graph_service
app.state.templates = templates

# ── Include routers ───────────────────────────────────────────
app.include_router(entity.router)
app.include_router(search.router)
app.include_router(sparql_route.router)
app.include_router(ontology.router)

# ── Trang chủ ─────────────────────────────────────────────────
@app.get("/", response_class=HTMLResponse, tags=["UI"])
async def home(request: Request):
    """Trang chủ VI-DBPedia."""
    gs: GraphService = request.app.state.graph_service
    stats = gs.get_stats()
    featured = gs.get_featured_entities(limit=6)
    return templates.TemplateResponse("index.html", {
        "request": request,
        "stats": stats,
        "featured": featured,
        "title": "VI-DBPedia – Cơ sở tri thức tiếng Việt",
    })

@app.get("/about", response_class=HTMLResponse, tags=["UI"])
async def about(request: Request):
    return templates.TemplateResponse("about.html", {
        "request": request,
        "title": "Giới thiệu – VI-DBPedia",
    })
