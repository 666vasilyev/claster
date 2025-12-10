from sqlalchemy.orm import DeclarativeBase
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import Integer, Text, DateTime, ForeignKey, String, Boolean
from datetime import datetime

class Base(DeclarativeBase):
	pass

class CommentORM(Base):
	__tablename__ = "comments"

	id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
	post_id: Mapped[int] = mapped_column(Integer, ForeignKey("posts.post_id", ondelete="CASCADE"), nullable=False, index=True)
	owner_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
	text: Mapped[str] = mapped_column(Text, nullable=False)
	created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
	author_id: Mapped[int] = mapped_column(Integer, nullable=True) 
