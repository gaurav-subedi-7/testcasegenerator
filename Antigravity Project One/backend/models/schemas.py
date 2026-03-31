from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, EmailStr, Field


# ──────────────────────────────────────────────
# Auth Schemas
# ──────────────────────────────────────────────
class LoginRequest(BaseModel):
    email: str = Field(..., min_length=1, description="Email or username")
    password: str = Field(..., min_length=1)


class RegisterRequest(BaseModel):
    username: str = Field(..., min_length=3, max_length=100)
    email: EmailStr
    password: str = Field(..., min_length=6)


class TokenResponse(BaseModel):
    success: bool = True
    token: str
    user: "UserPublic"


class UserPublic(BaseModel):
    name: str
    role: str = "User"

    class Config:
        from_attributes = True


# ──────────────────────────────────────────────
# Test Case Schemas
# ──────────────────────────────────────────────
class TestCaseItem(BaseModel):
    id: str
    title: str
    preconditions: str
    steps: str
    expectedResult: str
    priority: str  # High, Medium, Low


class GenerateUATRequest(BaseModel):
    manual_text: Optional[str] = None
    epic_id: Optional[str] = None
    story_id: Optional[str] = None
    test_case_id: Optional[str] = None


class GenerateStoryRequest(BaseModel):
    text: str = Field(..., min_length=1)
    story_id: Optional[str] = None


class GenerateResponse(BaseModel):
    success: bool = True
    testCases: List[TestCaseItem] = []


# ──────────────────────────────────────────────
# Jira Schemas
# ──────────────────────────────────────────────
class JiraGenerateResponse(BaseModel):
    success: bool = True
    testCases: List[TestCaseItem] = []
    storyTitle: Optional[str] = None


# ──────────────────────────────────────────────
# Configuration Schemas
# ──────────────────────────────────────────────
class ConfigSaveRequest(BaseModel):
    jira_base_url: Optional[str] = ""
    jira_email: Optional[str] = ""
    jira_api_token: Optional[str] = ""
    llm_api_key: Optional[str] = ""


class ConfigResponse(BaseModel):
    success: bool = True
    jira_base_url: str = ""
    jira_email: str = ""
    jira_api_token: str = ""  # Masked in the route
    llm_api_key: str = ""     # Masked in the route


class ConfigSaveResponse(BaseModel):
    success: bool = True
    message: str = "Configuration saved successfully."


# ──────────────────────────────────────────────
# History Schemas
# ──────────────────────────────────────────────
class HistoryItem(BaseModel):
    id: str
    date: str
    type: str
    itemsGenerated: int
    author: str

    class Config:
        from_attributes = True


class HistoryDetailItem(BaseModel):
    id: int
    date: str
    type: str
    input_data: Optional[str] = None
    testCases: List[TestCaseItem] = []
    author: str


class HistoryListResponse(BaseModel):
    success: bool = True
    history: List[HistoryItem] = []


class HistoryDetailResponse(BaseModel):
    success: bool = True
    record: Optional[HistoryDetailItem] = None


# ──────────────────────────────────────────────
# Dashboard Schemas
# ──────────────────────────────────────────────
class DashboardStats(BaseModel):
    totalGenerated: int = 0
    thisWeek: int = 0
    jiraSynced: int = 0
    activeUsers: int = 0


class DashboardResponse(BaseModel):
    success: bool = True
    stats: DashboardStats


# ──────────────────────────────────────────────
# Generic Message
# ──────────────────────────────────────────────
class MessageResponse(BaseModel):
    success: bool = True
    message: str = ""
