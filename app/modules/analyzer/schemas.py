"""
AI 分析输入/输出的 Pydantic 模式定义。
"""

from pydantic import BaseModel, Field


class AnalysisInput(BaseModel):
    product_id: str
    title: str
    author: str = ""
    price_gbp: float = 0.0
    total_sales: int = 0
    daily_sales: int = 0
    total_reviews: int = 0
    avg_rating: float = 0.0
    video_count: int = 0


class AnalysisResult(BaseModel):
    product_id: str
    score: int = Field(..., ge=0, le=100)
    reason: str = Field(..., max_length=256)
    latency_ms: int = 0


class BatchAnalysisRequest(BaseModel):
    products: list[AnalysisInput]


class BatchAnalysisResponse(BaseModel):
    results: list[AnalysisResult]
