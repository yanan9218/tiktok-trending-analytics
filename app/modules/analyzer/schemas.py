"""
AI 分析输入/输出的 Pydantic 模式定义。
"""

from pydantic import BaseModel, Field


class AnalysisInput(BaseModel):
    product_id: str
    title: str
    price_gbp: float
    total_sales: int
    daily_sales: int
    total_reviews: int
    avg_rating: float
    video_count: int


class AnalysisResult(BaseModel):
    product_id: str
    score: int = Field(..., ge=0, le=100)
    reason: str = Field(..., max_length=256)
    latency_ms: int = 0


class BatchAnalysisRequest(BaseModel):
    products: list[AnalysisInput]


class BatchAnalysisResponse(BaseModel):
    results: list[AnalysisResult]
