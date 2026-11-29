"""TXT / MD / PDF / DOCX 附件解析与合并。"""
from dataclasses import dataclass

from app.core.response import APIError
from app.core.settings import settings


@dataclass
class ParsedFile:
    filename: str
    path: str
    content_type: str
    status: str
    summary: str
    text: str


ALLOWED_SUFFIXES = {".txt", ".md", ".pdf", ".docx"}


def parse_attachment(filename: str, path: str, content: bytes) -> ParsedFile:
    suffix = "." + filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if suffix not in ALLOWED_SUFFIXES:
        raise APIError(400, f"不支持的文件类型：{suffix or '未知'}")
    if len(content) > settings.max_upload_mb * 1024 * 1024:
        raise APIError(400, f"单文件超过 {settings.max_upload_mb}MB 上限")

    try:
        if suffix in (".txt", ".md"):
            text = content.decode("utf-8", errors="replace")
        elif suffix == ".pdf":
            from io import BytesIO

            from pypdf import PdfReader

            reader = PdfReader(BytesIO(content))
            if reader.is_encrypted:
                raise ValueError("加密 PDF 无法解析")
            text = "\n".join(page.extract_text() or "" for page in reader.pages)
        else:
            from io import BytesIO

            from docx import Document

            doc = Document(BytesIO(content))
            parts = [p.text for p in doc.paragraphs if p.text.strip()]
            for table in doc.tables:
                for row in table.rows:
                    parts.append(" | ".join(cell.text for cell in row.cells))
            text = "\n".join(parts)

        status = "success" if text.strip() else "warn"
        summary = text[:300]
        return ParsedFile(filename, path, suffix.lstrip("."), status, summary, text)
    except Exception as exc:
        return ParsedFile(filename, path, suffix.lstrip("."), "failed", str(exc), "")


def merge_content(text_content: str | None, parsed: list[ParsedFile]) -> str:
    """文本框在前，附件按上传顺序追加，并按上限截断。"""
    parts = [text_content or ""]
    parts.extend(f"\n\n--- 附件：{p.filename} ---\n{p.text}" for p in parsed if p.text)
    merged = "".join(parts).strip()
    limit = settings.max_merged_kb * 1024
    if len(merged.encode("utf-8")) > limit:
        merged = merged.encode("utf-8")[:limit].decode("utf-8", errors="ignore")
    return merged


def chunk_text(text: str, size_kb: int | None = None) -> list[str]:
    size = (size_kb or settings.max_merged_kb) * 1024
    raw = text.encode("utf-8")
    return [raw[i:i + size].decode("utf-8", errors="ignore") for i in range(0, len(raw), size)]
