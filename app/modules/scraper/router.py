"""
REST API 路由 — 爬虫模块。
"""

from fastapi import APIRouter, HTTPException

from app.modules.scraper.schemas import ScrapeRequest, ScrapeResult
from app.modules.scraper import service

router = APIRouter(prefix="/api/v1/scraper", tags=["数据采集"])


@router.post("/scrape", response_model=ScrapeResult, summary="启动商品抓取任务")
async def api_scrape(req: ScrapeRequest):
    """根据类目关键词和时间范围抓取 TikTok 商品数据。"""
    products = await service.run_scrape(req.category, req.time_range)
    return ScrapeResult(
        category=req.category,
        time_range=req.time_range,
        total_products=len(products),
        products=products,
    )
