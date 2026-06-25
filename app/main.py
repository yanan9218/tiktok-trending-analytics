"""
FastAPI 应用入口。

注册所有路由，通过 lifespan 管理数据库生命周期。
"""

import os
import sys
from contextlib import asynccontextmanager
from pathlib import Path

# Windows 兼容：Playwright 需要 ProactorEventLoop 支持子进程
if sys.platform == "win32":
    import asyncio
    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles

from app.core.config import get_settings
from app.modules.user_pool.router import router as user_pool_router
from app.modules.scraper.router import router as scraper_router
from app.modules.analyzer.router import router as analyzer_router

settings = get_settings()

STATIC_DIR = Path(__file__).parent / "static"


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期 — 启动/关闭钩子。"""
    # 启动时：初始化数据库 + 加载持久化用户
    from app.core.database import init_db
    await init_db()
    from app.modules.user_pool import service
    await service.load_users_from_db()
    yield
    # 关闭时：释放数据库连接池
    from app.core.database import engine
    await engine.dispose()


app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    lifespan=lifespan,
    docs_url=None,          # 关闭默认 docs，使用自定义本地版本
    redoc_url="/redoc",
)

# CORS — 允许 Streamlit 等前端跨域访问
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册路由
app.include_router(user_pool_router)
app.include_router(scraper_router)
app.include_router(analyzer_router)


@app.get("/api/v1/health", tags=["系统健康"])
async def health_check():
    """基础健康检查接口。"""
    return {"status": "正常", "service": settings.APP_NAME}


# ── 自定义 Swagger UI（本地静态文件，无需 CDN） ────────────

@app.get("/docs", tags=["系统"], include_in_schema=False)
async def custom_swagger_ui():
    """使用本地 Swagger UI 静态文件的文档页面。"""
    html = f"""
<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<link rel="stylesheet" href="/static/swagger/swagger-ui.css">
<title>{settings.APP_NAME} - Swagger UI</title>
</head>
<body>
<div id="swagger-ui"></div>
<script src="/static/swagger/swagger-ui-bundle.js"></script>
<script>
const ui = SwaggerUIBundle({{
    url: '/openapi.json',
    dom_id: '#swagger-ui',
    layout: 'BaseLayout',
    deepLinking: true,
    showExtensions: true,
    showCommonExtensions: true,
    presets: [
        SwaggerUIBundle.presets.apis,
        SwaggerUIBundle.SwaggerUIStandalonePreset
    ],
}})
</script>
</body>
</html>"""
    return HTMLResponse(html)


# 挂载静态文件目录
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=settings.DEBUG)
