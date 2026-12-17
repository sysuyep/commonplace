"""FastAPI 主应用组装：挂载全量 API 路由并托管编译后的本地 Web 工作台静态资源。"""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles

from .. import __version__
from .api_books import router as books_router
from .api_checkup import router as checkup_router
from .api_dialogue import router as dialogue_router
from .api_export import router as export_router
from .api_gallery import router as gallery_router
from .api_graph import router as graph_router
from .api_roundtable import router as roundtable_router
from .api_settings import router as settings_router
from .deps import create_runtime

WEB_DIST_DIR = Path(__file__).resolve().parent.parent / "web_dist"


def create_app(
    *,
    home_override: str | Path | None = None,
    demo: bool = False,
    vault_dir: str | Path | None = None,
) -> FastAPI:
    app = FastAPI(
        title="Reading Synthesis 2.0",
        version=__version__,
        description="Reading Synthesis 2.0 本地阅读服务接口",
    )
    app.state.runtime = create_runtime(home_override=home_override, demo=demo, vault_dir=vault_dir)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=[
            "http://127.0.0.1:5173",
            "http://localhost:5173",
            "http://127.0.0.1:8765",
            "http://localhost:8765",
        ],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    for router in (
        gallery_router,
        settings_router,
        books_router,
        dialogue_router,
        graph_router,
        roundtable_router,
        checkup_router,
        export_router,
    ):
        app.include_router(router)

    assets_dir = WEB_DIST_DIR / "assets"
    if assets_dir.is_dir():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    def serve_spa(full_path: str):
        if full_path.startswith("api/"):
            return HTMLResponse(status_code=404, content="API 路径不存在")
        candidate = WEB_DIST_DIR / full_path
        if full_path and candidate.is_file():
            return FileResponse(candidate)
        index_html = WEB_DIST_DIR / "index.html"
        if index_html.is_file():
            return FileResponse(index_html)
        return HTMLResponse(
            content=(
                "<!doctype html><html lang='zh-CN'><meta charset='utf-8'/>"
                "<title>Reading Synthesis 2.0</title>"
                "<body style='font-family:Noto Serif SC,Songti SC,serif;background:#ffffff;color:#14171f;padding:48px;'>"
                "<h1>Reading Synthesis 2.0 本地服务已就绪</h1>"
                "<p>前端页面尚未构建，请先在 <code>web/</code> 目录执行 <code>npm run build</code>，"
                "或访问 <a href='/docs'>/docs</a> 查看接口文档。</p></body></html>"
            )
        )

    return app
