"""全平台统一枚举常量：禁止在代码中散落字符串。"""

CASE_TYPE_UI = "ui"
CASE_TYPE_API = "api"

EXEC_BROWSER_AGENT = "browser_agent"
EXEC_API_RUNNER = "api_runner"

SOURCE_CHOICES = ("requirement", "scene", "api_doc", "manual")
REVIEW_PENDING = "pending"
REVIEW_APPROVED = "approved"
REVIEW_REJECTED = "rejected"
REVIEW_CHOICES = (REVIEW_PENDING, REVIEW_APPROVED, REVIEW_REJECTED)

PRIORITY_CHOICES = ("P0", "P1", "P2")

RUN_QUEUED = "queued"
RUN_RUNNING = "running"
RUN_SUCCESS = "success"
RUN_PARTIAL = "partial"
RUN_FAILED = "failed"
RUN_STATUS_CHOICES = (RUN_QUEUED, RUN_RUNNING, RUN_SUCCESS, RUN_PARTIAL, RUN_FAILED)

RESULT_PASSED = "passed"
RESULT_FAILED = "failed"
RESULT_BLOCKED = "blocked"
RESULT_ERROR = "error"
RESULT_PENDING = "pending"
RESULT_PENDING_REVIEW = "pending_review"
RESULT_STATUS_CHOICES = (
    RESULT_PASSED, RESULT_FAILED, RESULT_BLOCKED,
    RESULT_ERROR, RESULT_PENDING, RESULT_PENDING_REVIEW,
)
BLOCKING_RESULTS = (RESULT_FAILED, RESULT_BLOCKED, RESULT_ERROR)

DEFECT_STATUS_CHOICES = ("new", "fixed", "retesting", "closed")
REPORT_SCOPE_CHOICES = ("project", "selected_runs", "selected_cases")
INPUT_TYPE_CHOICES = ("text", "file", "mixed")

FAILURE_TYPES = (
    "param_error", "auth_error", "not_found",
    "server_error", "timeout", "assertion_mismatch",
)
MODEL_STAGES = (
    "requirement_analysis", "case_gen", "scene_recognize",
    "api_case_gen", "api_assert", "ui_assert",
    "failure_analysis", "report_gen",
)
