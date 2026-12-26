from sqlalchemy import Column, ForeignKey, Integer, String
from sqlalchemy.dialects.postgresql import JSONB, UUID

from app.db.models.base_mixin import TimestampMixin, UUIDMixin
from app.db.session import Base


class VitaminDDesign(Base, UUIDMixin, TimestampMixin):
    """A vitamin D food designed by a user for themselves or a family member. No name is stored for the person."""
    __tablename__ = "vitamin_d_designs"

    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    format_slug = Column(String(32), nullable=False)
    dose_iu = Column(Integer, nullable=False)
    request = Column(JSONB, nullable=False)
    result = Column(JSONB, nullable=False)
    rule_version = Column(String(64), nullable=False)
