"""SQLAlchemy 数据模型：集中导入以确保 Alembic metadata 完整。"""
from app.models.base import Base  # noqa: F401
from app.models.project import Project
from app.models.environment import Environment
from app.models.requirement import Requirement
from app.models.scene import TestScene
from app.models.api import ApiCollection, ApiInfo
from app.models.case import TestCase, CaseVersion, CaseReview
from app.models.suite import TestSuite, SuiteItem
from app.models.run import TestRun
from app.models.result import UICaseResult, APICaseResult, StepScreenshot
from app.models.defect import Defect
from app.models.report import SummaryReport
from app.models.user import User, AuditLog
from app.models.logs import ModelConfig, LLMCallLog
from app.models.generation import GenerationTask

__all__ = [
    "Base", "Project", "Environment", "Requirement", "TestScene",
    "ApiCollection", "ApiInfo", "TestCase", "CaseVersion", "CaseReview",
    "TestSuite", "SuiteItem", "TestRun", "UICaseResult", "APICaseResult",
    "StepScreenshot", "Defect", "SummaryReport", "User", "AuditLog",
    "ModelConfig", "LLMCallLog", "GenerationTask",
]
