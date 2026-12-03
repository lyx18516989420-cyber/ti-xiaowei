from datetime import datetime

from sqlalchemy import func, DateTime, ForeignKey, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class QARecord(Base):
    __tablename__ = "qa_records"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    device_name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    device_model: Mapped[str | None] = mapped_column(String(100), nullable=True)
    fault_description: Mapped[str] = mapped_column(Text, nullable=False)
    retrieved_context: Mapped[str] = mapped_column(Text, nullable=False)
    answer: Mapped[str | None] = mapped_column(Text, nullable=True)
    references_json: Mapped[list[dict] | None] = mapped_column(JSON, nullable=True)
    llm_model: Mapped[str | None] = mapped_column(String(100), nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="success", nullable=False, index=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)

    # LLM 输出标注与修正字段
    is_correct: Mapped[str | None] = mapped_column(String(20), nullable=True, index=True)  # correct / partial / incorrect / None(未标注)
    correction: Mapped[str | None] = mapped_column(Text, nullable=True)  # 用户修正后的建议内容
    correction_note: Mapped[str | None] = mapped_column(String(500), nullable=True)  # 标注备注/说明
    corrected_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)  # 标注人
    corrected_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)  # 标注时间
    saved_to_knowledge: Mapped[bool] = mapped_column(default=False, nullable=False)  # 修正内容是否已回写知识库

    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    user = relationship("User", foreign_keys=[user_id])
    corrector = relationship("User", foreign_keys=[corrected_by])
