"""测试隔离：自测使用独立临时数据库，绝不污染正式运行数据。"""
import os
from pathlib import Path

TEST_DB = Path(__file__).resolve().parent / "test_runtime.db"
os.environ["DATABASE_URL"] = f"sqlite+pysqlite:///{TEST_DB.as_posix()}"
