"""TXT / MD / PDF / DOCX / XLSX / CSV 附件解析与合并。"""
import csv
import io
import zipfile
from dataclasses import dataclass
from xml.etree import ElementTree as ET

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


ALLOWED_SUFFIXES = {".txt", ".md", ".pdf", ".docx", ".xlsx", ".csv"}


def _local(tag: str) -> str:
    """剥离 XML 命名空间，返回标签本地名。"""
    return tag.split("}", 1)[-1]


def _xlsx_text(content: bytes) -> str:
    """仅用标准库解析 xlsx：读取共享字符串表与各工作表，按行拼成竖线分隔文本。

    不依赖 openpyxl，避免为单一功能引入第三方依赖；不支持 .xls 旧版二进制格式。
    """
    with zipfile.ZipFile(io.BytesIO(content)) as archive:
        names = set(archive.namelist())
        shared: list[str] = []
        if "xl/sharedStrings.xml" in names:
            root = ET.fromstring(archive.read("xl/sharedStrings.xml"))
            for si in root:
                if _local(si.tag) != "si":
                    continue
                shared.append("".join(node.text or "" for node in si.iter() if _local(node.tag) == "t"))

        sheets = sorted(
            name for name in names
            if name.startswith("xl/worksheets/sheet") and name.endswith(".xml")
        )
        lines: list[str] = []
        for sheet in sheets:
            root = ET.fromstring(archive.read(sheet))
            for row in root.iter():
                if _local(row.tag) != "row":
                    continue
                cells: list[str] = []
                for cell in row:
                    if _local(cell.tag) != "c":
                        continue
                    kind = cell.get("t")
                    value = ""
                    if kind == "inlineStr":
                        value = "".join(
                            node.text or "" for node in cell.iter() if _local(node.tag) == "t"
                        )
                    else:
                        holder = next((node for node in cell if _local(node.tag) == "v"), None)
                        if holder is not None and holder.text is not None:
                            if kind == "s":
                                try:
                                    value = shared[int(holder.text)]
                                except (ValueError, IndexError):
                                    value = holder.text
                            else:
                                value = holder.text
                    cells.append(value.strip())
                while cells and not cells[-1]:
                    cells.pop()
                if cells:
                    lines.append(" | ".join(cells))
    return "\n".join(lines)


def _csv_text(content: bytes) -> str:
    """按 UTF-8(BOM) → GBK 顺序解码 CSV，再统一为竖线分隔文本。"""
    text = None
    for encoding in ("utf-8-sig", "gbk", "utf-8"):
        try:
            text = content.decode(encoding)
            break
        except UnicodeDecodeError:
            continue
    if text is None:
        text = content.decode("utf-8", errors="replace")
    rows = csv.reader(io.StringIO(text))
    return "\n".join(
        " | ".join(cell.strip() for cell in row) for row in rows if any(cell.strip() for cell in row)
    )


def parse_attachment(filename: str, path: str, content: bytes) -> ParsedFile:
    suffix = "." + filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if suffix in (".xls", ".xlsm", ".et"):
        raise APIError(400, "暂不支持旧版 Excel（.xls）格式，请在 Excel/WPS 中另存为 .xlsx 后再上传")
    if suffix in (".doc", ".wps"):
        raise APIError(400, "暂不支持旧版 Word（.doc）格式，请另存为 .docx 后再上传")
    if suffix not in ALLOWED_SUFFIXES:
        raise APIError(400, f"不支持的文件类型：{suffix or '未知'}（支持 txt、md、pdf、docx、xlsx、csv）")
    if len(content) > settings.max_upload_mb * 1024 * 1024:
        raise APIError(400, f"单文件超过 {settings.max_upload_mb}MB 上限")

    try:
        if suffix in (".txt", ".md"):
            text = content.decode("utf-8", errors="replace")
        elif suffix == ".csv":
            text = _csv_text(content)
        elif suffix == ".xlsx":
            text = _xlsx_text(content)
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
