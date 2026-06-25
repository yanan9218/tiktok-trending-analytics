"""
DeepSeek AI 分析服务 — 调用兼容 OpenAI 的 API。

使用指向 DeepSeek 基础 URL 的 `openai` SDK。
每个产品通过结构化系统提示词单独分析。
"""

import json
import logging
import time
from typing import Sequence

from openai import AsyncOpenAI

from app.core.config import get_settings
from app.modules.analyzer.prompt import build_product_prompt
from app.modules.analyzer.schemas import AnalysisInput, AnalysisResult

logger = logging.getLogger(__name__)
settings = get_settings()

_client: AsyncOpenAI | None = None


def _get_client() -> AsyncOpenAI:
    global _client
    if _client is None:
        _client = AsyncOpenAI(
            api_key=settings.DEEPSEEK_API_KEY,
            base_url=settings.DEEPSEEK_BASE_URL,
        )
    return _client


async def analyze_product(product: AnalysisInput) -> AnalysisResult:
    """
    向 DeepSeek 发送单个产品并解析结构化评分。

    返回包含 score(0-100)、reason 和 latency 的 AnalysisResult。
    """
    if not settings.DEEPSEEK_API_KEY:
        logger.warning("DEEPSEEK_API_KEY 未设置 — 返回模拟分析结果")
        return AnalysisResult(
            product_id=product.product_id,
            score=75,
            reason="模拟评分: 请配置 DeepSeek 密钥",
            latency_ms=0,
        )

    client = _get_client()
    messages = build_product_prompt(product.model_dump())
    t0 = time.monotonic()

    try:
        resp = await client.chat.completions.create(
            model=settings.DEEPSEEK_MODEL,
            messages=messages,
            temperature=0.3,  # 低温设置，保证评分一致性
            max_tokens=128,
        )
        latency = int((time.monotonic() - t0) * 1000)

        raw = resp.choices[0].message.content or "{}"
        parsed = _parse_response(raw)

        return AnalysisResult(
            product_id=product.product_id,
            score=parsed.get("score", 50),
            reason=parsed.get("reason", "")[:256],
            latency_ms=latency,
        )

    except Exception as exc:
        logger.exception("AI 分析产品 %s 失败", product.product_id)
        return AnalysisResult(
            product_id=product.product_id,
            score=0,
            reason=f"分析失败: {str(exc)[:50]}",
            latency_ms=int((time.monotonic() - t0) * 1000),
        )


async def batch_analyze(products: Sequence[AnalysisInput]) -> list[AnalysisResult]:
    """
    顺序分析多个产品（遵守速率限制）。
    生产环境建议使用带信号量的 asyncio.gather。
    """
    results = []
    for product in products:
        result = await analyze_product(product)
        results.append(result)
    return results


def _parse_response(raw: str) -> dict:
    """
    解析模型的响应 — 容忍 markdown 代码围栏
    以及 JSON 前后的空白字符。
    """
    raw = raw.strip()
    # 移除 markdown 代码围栏（如果存在）
    if raw.startswith("```"):
        raw = raw.strip("`").strip()
        if raw.startswith("json"):
            raw = raw[4:].strip()

    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        # 回退方案：尝试通过正则表达式提取评分
        import re

        score_match = re.search(r'"score"\s*:\s*(\d+)', raw)
        reason_match = re.search(r'"reason"\s*:\s*"([^"]+)"', raw)
        data = {
            "score": int(score_match.group(1)) if score_match else 50,
            "reason": reason_match.group(1) if reason_match else "解析失败: 非JSON返回",
        }

    return {
        "score": max(0, min(100, int(data.get("score", 50)))),
        "reason": str(data.get("reason", ""))[:256],
    }
