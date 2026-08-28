from datetime import datetime

from sqlalchemy import BigInteger, DateTime, Float, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Product(Base):
    __tablename__ = "products"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    product_id: Mapped[str] = mapped_column(
        String(64), unique=True, nullable=False, comment="TikTok 唯一商品 ID"
    )
    title: Mapped[str] = mapped_column(String(512), default="", comment="商品标题")
    author: Mapped[str] = mapped_column(
        String(128), default="", comment="视频作者", server_default=""
    )
    category: Mapped[str] = mapped_column(
        String(128), default="", comment="商品分类关键词", index=True
    )
    price_gbp: Mapped[float] = mapped_column(
        Float, default=0.0, comment="英镑价格"
    )
    total_sales: Mapped[int] = mapped_column(
        BigInteger, default=0, comment="总销量/播放量"
    )
    daily_sales: Mapped[int] = mapped_column(
        Integer, default=0, comment="日增量销量"
    )
    total_reviews: Mapped[int] = mapped_column(
        BigInteger, default=0, comment="总评论数"
    )
    avg_rating: Mapped[float] = mapped_column(
        Float, default=0.0, comment="平均评分（0-5）"
    )
    video_count: Mapped[int] = mapped_column(
        BigInteger, default=0, comment="点赞数/关联视频数量"
    )
    ai_score: Mapped[int | None] = mapped_column(
        Integer, nullable=True, comment="AI 预测热门分数（0-100）"
    )
    ai_reason: Mapped[str | None] = mapped_column(
        String(256), nullable=True, comment="AI 分析简短原因"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    # relationships
    snapshots = relationship("DailySalesSnapshot", back_populates="product")
    analysis_reports = relationship("AIAnalysisReport", back_populates="product")
