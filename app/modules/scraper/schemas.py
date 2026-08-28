"""
爬取器输入/输出模式定义。
"""

from datetime import datetime
from pydantic import BaseModel, Field


class ScrapeRequest(BaseModel):
    category: str = Field(..., description="产品类目关键词，例如 'Beauty Tools'")
    time_range: str = Field(default="7d", pattern=r"^(7d|30d|90d)$")


class ScrapedProduct(BaseModel):
    product_id: str
    title: str
    author: str = ""
    price_gbp: float
    total_sales: int
    daily_sales: int
    total_reviews: int
    avg_rating: float
    video_count: int
    scraped_at: str = Field(default_factory=lambda: datetime.utcnow().isoformat())

    class Config:
        from_attributes = True


class ScrapeResult(BaseModel):
    category: str
    time_range: str
    total_products: int
    products: list[ScrapedProduct]
