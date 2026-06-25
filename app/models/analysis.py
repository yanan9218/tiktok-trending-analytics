from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.types import JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class AIAnalysisReport(Base):
    __tablename__ = "ai_analysis_reports"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    product_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("products.product_id"), nullable=False
    )
    score: Mapped[int] = mapped_column(Integer, nullable=False, comment="AI 评分 0-100")
    reason: Mapped[str] = mapped_column(
        String(256), nullable=False, comment="简短原因"
    )
    raw_input: Mapped[dict] = mapped_column(JSON, nullable=False)
    raw_output: Mapped[dict] = mapped_column(JSON, nullable=False)
    prompt_version: Mapped[str] = mapped_column(
        String(32), default="v1", nullable=False
    )
    model_name: Mapped[str] = mapped_column(String(64), default="")
    latency_ms: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    # relationships
    product = relationship("Product", back_populates="analysis_reports")
