import os

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from app.api import audit, auth, backup, cases, dashboard, devices, faults, files, health, inspections, knowledge, maintenance, qa, search, users
from app.core.config import settings


def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.app_name,
        description="面向电梯扶梯维保场景的多模态知识检索与标准化作业辅助系统",
        version="0.1.0",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.exception_handler(HTTPException)
    async def http_exception_handler(request: Request, exc: HTTPException):
        return JSONResponse(
            status_code=exc.status_code,
            content={"code": exc.status_code, "message": exc.detail, "data": {}},
            headers=exc.headers,
        )

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(request: Request, exc: RequestValidationError):
        return JSONResponse(
            status_code=422,
            content={"code": 422, "message": "请求参数校验失败", "data": exc.errors()},
        )

    app.include_router(health.router)
    app.include_router(audit.router)
    app.include_router(auth.router)
    app.include_router(backup.router)
    app.include_router(cases.router)
    app.include_router(dashboard.router)
    app.include_router(devices.router)
    app.include_router(faults.router)
    app.include_router(files.router)
    app.include_router(inspections.router)
    app.include_router(knowledge.router)
    app.include_router(maintenance.router)
    app.include_router(search.router)
    app.include_router(qa.router)
    app.include_router(users.router)

    # ---- 挂载前端静态文件（生产模式）----
    # 前端 dist 目录可能在 backend/../frontend/dist 或 backend/../dist
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    dist_candidates = [
        os.path.join(base_dir, "frontend", "dist"),   # 项目根/frontend/dist
        os.path.join(base_dir, "dist"),                 # 项目根/dist
        os.path.join(os.path.dirname(os.path.abspath(__file__)), "static"),  # backend/static
    ]
    frontend_dist = next((p for p in dist_candidates if os.path.isdir(p)), None)

    if frontend_dist:
        # 挂载 assets 等静态资源
        app.mount("/assets", StaticFiles(directory=os.path.join(frontend_dist, "assets")), name="assets")

        # SPA fallback: 所有非 /api 路径返回 index.html
        index_html = os.path.join(frontend_dist, "index.html")

        @app.get("/")
        async def serve_index():
            return FileResponse(index_html)

        @app.get("/{full_path:path}")
        async def serve_spa(full_path: str):
            # 如果是 API 路径，交由 FastAPI 路由处理（不会被触发，因为路由已注册）
            file_path = os.path.join(frontend_dist, full_path)
            if full_path and os.path.isfile(file_path):
                return FileResponse(file_path)
            return FileResponse(index_html)

    return app


app = create_app()
