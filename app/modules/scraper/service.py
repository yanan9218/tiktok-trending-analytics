"""
爬取编排服务 — 业务逻辑层。
"""

import logging
from datetime import datetime

from app.core.database import async_session_factory
from app.models.product import Product
from app.modules.scraper.client import TikTokClient
from app.modules.scraper.schemas import ScrapedProduct
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

logger = logging.getLogger(__name__)


async def run_scrape(category: str, time_range: str = "7d") -> list[ScrapedProduct]:
    """
    对 *category* 在 *time_range* 范围内执行完整的爬取流程。

    1. 从 TikTok 收集原始商品数据
    2. 去重（UPSERT 到数据库）
    3. 返回供 AI 分析的新商品列表
    """
    client = TikTokClient()
    max_pages = _max_pages_for_range(time_range)
    collected: list[ScrapedProduct] = []

    async for raw_item in client.scrape_category(category, max_pages=max_pages):
        product = ScrapedProduct(
            product_id=raw_item["product_id"],
            title=raw_item["title"],
            author=raw_item.get("author", ""),
            price_gbp=raw_item["price_gbp"],
            total_sales=raw_item["total_sales"],
            daily_sales=raw_item["daily_sales"],
            total_reviews=raw_item["total_reviews"],
            avg_rating=raw_item["avg_rating"],
            video_count=raw_item["video_count"],
        )
        collected.append(product)
        await _upsert_product(product, category)


    logger.info(
        "爬取完成：category=%s, range=%s, products=%d",
        category, time_range, len(collected),
    )
    return collected


async def _upsert_product(product: ScrapedProduct, category: str = "") -> None:
    """在数据库中插入或更新商品记录。"""
    async with async_session_factory() as session:
        result = await session.execute(
            select(Product).where(Product.product_id == product.product_id)
        )
        existing = result.scalar_one_or_none()

        if existing:
            existing.category = category or existing.category
            existing.title = product.title
            existing.author = product.author
            existing.price_gbp = product.price_gbp
            existing.total_sales = product.total_sales
            existing.daily_sales = product.daily_sales
            existing.total_reviews = product.total_reviews
            existing.avg_rating = product.avg_rating
            existing.video_count = product.video_count
        else:
            session.add(
                Product(
                    product_id=product.product_id,
                    title=product.title,
                    author=product.author,
                    category=category,
                    price_gbp=product.price_gbp,
                    total_sales=product.total_sales,
                    daily_sales=product.daily_sales,
                    total_reviews=product.total_reviews,
                    avg_rating=product.avg_rating,
                    video_count=product.video_count,
                )
            )
        await session.commit()


def _max_pages_for_range(time_range: str) -> int:
    """将时间范围映射为合理的页面深度（真人模式每页较慢，控制页数）。"""
    return {"7d": 2, "30d": 3, "90d": 5}.get(time_range, 2)