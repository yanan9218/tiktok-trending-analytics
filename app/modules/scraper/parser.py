"""
基于 Parsel 的备用解析器 — 用于 JSON API 无法返回结构化数据时，
从 DOM / 嵌入式 JSON-LD 中提取数据的 HTML 解析方案。
"""

import json
import logging

import parsel

logger = logging.getLogger(__name__)


def parse_product_from_html(html: str) -> list[dict]:
    """
    备用 HTML 解析器 — 使用 parsel（CSS / XPath 选择器）从 TikTok
    商品页面提取商品数据。

    当 JSON API 不可用时，用于爬取渲染后的 HTML。
    """
    sel = parsel.Selector(html)
    products = []

    # Look for SIGAL data in <script id="__SIGAL_DATA__">
    sigal_scripts = sel.css('script#__SIGAL_DATA__::text').getall()
    for script in sigal_scripts:
        try:
            data = json.loads(script.strip())
            items = _extract_from_sigal(data)
            products.extend(items)
        except (json.JSONDecodeError, TypeError):
            pass

    # Fallback: try JSON-LD
    if not products:
        ld_scripts = sel.css('script[type="application/ld+json"]::text').getall()
        for script in ld_scripts:
            try:
                data = json.loads(script.strip())
                items = _extract_from_jsonld(data)
                products.extend(items)
            except (json.JSONDecodeError, TypeError):
                pass

    return products


def _extract_from_sigal(data: dict) -> list[dict]:
    """从 SIGAL_DATA 结构中提取商品信息。"""
    items = []
    modules = data.get("__DEFAULT_SCOPE__", {}).get("search", {}) or data.get("search", {})
    product_list = (
        modules.get("products")
        or modules.get("items")
        or modules.get("itemList", [])
    )
    for item in product_list:
        stats = item.get("stats", {})
        items.append(
            {
                "product_id": str(item.get("productId", "")),
                "title": item.get("title", ""),
                "price_gbp": float(item.get("price", 0)),
                "total_sales": int(stats.get("saleCount", 0)),
                "daily_sales": int(stats.get("dailySales", 0)),
                "total_reviews": int(stats.get("reviewCount", 0)),
                "avg_rating": float(stats.get("avgRating", 0)),
                "video_count": int(stats.get("videoCount", 0)),
            }
        )
    return items


def _extract_from_jsonld(data: dict) -> list[dict]:
    """从 JSON-LD 结构化数据中提取商品。"""
    items = []
    if isinstance(data, list):
        for entry in data:
            items.extend(_extract_from_jsonld(entry))
        return items
    if "@type" in data and "Product" in data.get("@type", ""):
        offers = data.get("offers", {})
        items.append(
            {
                "product_id": data.get("sku", data.get("productID", "")),
                "title": data.get("name", ""),
                "price_gbp": float(offers.get("price", 0)),
                "total_sales": 0,
                "daily_sales": 0,
                "total_reviews": int(data.get("reviewCount", 0)),
                "avg_rating": float(data.get("aggregateRating", {}).get("ratingValue", 0)),
                "video_count": 0,
            }
        )
    return items
