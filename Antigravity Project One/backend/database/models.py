import json
from datetime import datetime, timezone

from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from database.connection import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    username = Column(String(100), unique=True, nullable=False, index=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    # Relationships
    history = relationship("TestCaseHistory", back_populates="user", cascade="all, delete-orphan")
    configuration = relationship("Configuration", back_populates="user", uselist=False, cascade="all, delete-orphan")

    def __repr__(self):
        return f"<User(id={self.id}, username='{self.username}')>"


class TestCaseHistory(Base):
    __tablename__ = "test_cases_history"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    module_type = Column(String(20), nullable=False, index=True)  # UAT, STORY, JIRA
    input_data = Column(Text, nullable=True)
    generated_output = Column(Text, nullable=False)  # JSON stored as text for SQLite compat
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    # Relationships
    user = relationship("User", back_populates="history")

    def get_output_as_list(self):
        """Parse the stored JSON string into a Python list."""
        try:
            return json.loads(self.generated_output)
        except (json.JSONDecodeError, TypeError):
            return []

    def __repr__(self):
        return f"<TestCaseHistory(id={self.id}, module='{self.module_type}')>"


class Configuration(Base):
    __tablename__ = "configurations"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, unique=True)
    jira_base_url = Column(String(500), nullable=True, default="")
    jira_email = Column(String(255), nullable=True, default="")
    jira_api_token = Column(String(500), nullable=True, default="")
    llm_api_key = Column(String(500), nullable=True, default="")

    # Relationships
    user = relationship("User", back_populates="configuration")

    def __repr__(self):
        return f"<Configuration(id={self.id}, user_id={self.user_id})>"
