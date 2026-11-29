"""环境变量与全局配置。所有可变参数均通过环境变量注入，禁止硬编码。"""
from pathlib import Path
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # 运行环境
    env: str = "dev"
    debug: bool = True
    log_level: str = "INFO"

    # 数据库
    database_url: str = "sqlite+pysqlite:///./test_platform.db"

    # 模型
    llm_provider: str = "deepseek"
    llm_api_key: str = ""
    llm_model: str = "deepseek-chat"
    vision_model: str = "deepseek-vl"
    llm_base_url: str = "https://api.deepseek.com/v1"

    # 浏览器智能体
    browser_agent_url: str = "http://127.0.0.1:8001"
    browser_agent_token: str = ""

    # 异步
    celery_broker_url: str = "redis://127.0.0.1:6379/0"
    celery_result_backend: str = "redis://127.0.0.1:6379/1"
    max_browser_concurrency: int = 3
    max_api_concurrency: int = 10

    # 文件与证据
    screenshot_root: str = "./static/screenshots"
    upload_root: str = "./static/uploads"
    report_root: str = "./static/reports"
    screenshot_retention_days: int = 90
    max_upload_mb: int = 20
    max_merged_kb: int = 200
    max_response_kb: int = 64

    # 安全
    secret_key: str = "dev-secret-change-me"
    encryption_key: str = "dev-encryption-key-change-me"
    jwt_secret: str = "dev-jwt-secret-change-me"
    jwt_expire_minutes: int = 1440
    allowed_domains: str = "demo.com,api.demo.com,taobao.com,tmall.com"
    disk_watermark: float = 0.8

    # 判定
    ui_assert_confidence_min: float = 0.6

    @property
    def allowed_domain_list(self) -> List[str]:
        return [d.strip().lower() for d in self.allowed_domains.split(",") if d.strip()]

    def _resolve(self, path: str) -> Path:
        p = Path(path)
        return p if p.is_absolute() else BASE_DIR / p

    @property
    def screenshot_dir(self) -> Path:
        return self._resolve(self.screenshot_root)

    @property
    def upload_dir(self) -> Path:
        return self._resolve(self.upload_root)

    @property
    def report_dir(self) -> Path:
        return self._resolve(self.report_root)

    def ensure_dirs(self) -> None:
        for d in (self.screenshot_dir, self.upload_dir, self.report_dir):
            d.mkdir(parents=True, exist_ok=True)


settings = Settings()
