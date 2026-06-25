"""
REST API 路由 — AI 爆款分析。
"""

from fastapi import APIRouter

from app.modules.analyzer.schemas import (
    AnalysisInput,
    BatchAnalysisRequest,
    BatchAnalysisResponse,
)
from app.modules.analyzer import service

router = APIRouter(prefix="/api/v1/analyze", tags=["AI 爆款分析"])


@router.post("/batch", response_model=BatchAnalysisResponse, summary="批量 AI 爆款评分")
async def api_batch_analyze(req: BatchAnalysisRequest):
    """批量提交商品数据给 DeepSeek AI 进行爆款潜力评分。"""
    results = await service.batch_analyze(req.products)
    return BatchAnalysisResponse(results=results)


@router.post("/single", response_model=BatchAnalysisResponse, summary="单商品 AI 评分")
async def api_single_analyze(product: AnalysisInput):
    """分析单个商品的爆款潜力。"""
    result = await service.analyze_product(product)
    return BatchAnalysisResponse(results=[result])
