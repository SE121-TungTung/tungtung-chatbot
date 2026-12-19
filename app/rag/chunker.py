import re
from typing import List, Optional


def _extract_h1_title(text: str) -> str:
    for line in text.splitlines():
        s = line.strip()
        if s.startswith("# ") and not s.startswith("## "):
            return s[2:].strip()
    return ""


def _split_markdown_sections(text: str) -> list[tuple[str, str]]:
    """
    Tách tài liệu Markdown thành danh sách (section_heading, section_body)
    dựa theo đề mục cấp 2/3 (`## ` hoặc `### `), giữ nguyên toàn vẹn cấu trúc quy định & bảng.
    """
    sections: list[tuple[str, str]] = []
    current_heading = ""
    current_lines: list[str] = []

    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("## ") or stripped.startswith("### "):
            body = "\n".join(current_lines).strip()
            if body:
                sections.append((current_heading, body))
            current_heading = stripped.lstrip("#").strip()
            current_lines = [line]
        else:
            current_lines.append(line)

    tail = "\n".join(current_lines).strip()
    if tail:
        sections.append((current_heading, tail))

    return sections


def chunk_text(
    text: str,
    chunk_size: int = 1480,
    overlap: int = 180,
    doc_title: Optional[str] = None,
) -> List[str]:
    """
    Contextual Markdown Chunking (v2.2_contextual_md):
    1. Trích xuất tiêu đề chính (# H1) và các đề mục (## H2 / ### H3) trong tài liệu.
    2. Gộp tuần tự các đề mục liền kề chừng nào tổng độ dài <= `chunk_size` (1150 ký tự)
       để tránh phân mảnh vụn các quy chế/bảng biểu có nhiều mục liên quan trong cùng 1 tài liệu.
    3. Với các đề mục đơn lẻ dài vượt `chunk_size`, cắt tiếp bằng RecursiveCharacterTextSplitter
       (overlap 160) và gắn tiền tố gọn `[Tài liệu: <H1>]` lên các chunk không chứa tiêu đề gốc.
    """
    if not text or not text.strip():
        return []

    h1_title = (doc_title or _extract_h1_title(text)).strip()

    try:
        from langchain_text_splitters import RecursiveCharacterTextSplitter

        splitter = RecursiveCharacterTextSplitter(
            separators=["\n\n", "\n", ". ", "? ", "! ", "; ", " ", ""],
            chunk_size=chunk_size,
            chunk_overlap=overlap,
            length_function=len,
            is_separator_regex=False,
        )
    except Exception:
        splitter = None

    raw_sections = _split_markdown_sections(text)
    if not raw_sections:
        raw_sections = [("", text.strip())]

    # Gộp tuần tự các đề mục liền kề chừng nào vừa trong chunk_size để bảo toàn ngữ cảnh đa mục
    merged_sections: list[tuple[str, str]] = []
    for heading, body in raw_sections:
        if (
            merged_sections
            and len(merged_sections[-1][1]) + len(body) + 2 <= chunk_size
        ):
            prev_h, prev_b = merged_sections[-1]
            combined_h = " / ".join(p for p in (prev_h, heading) if p)
            merged_sections[-1] = (combined_h, f"{prev_b}\n\n{body}")
        else:
            merged_sections.append((heading, body))

    doc_prefix = f"[Tài liệu: {h1_title}]\n" if h1_title else ""
    final_chunks: list[str] = []

    for _, body in merged_sections:
        if len(body) <= chunk_size:
            sub_chunks = [body]
        elif splitter is not None:
            sub_chunks = [c.strip() for c in splitter.split_text(body) if c.strip()]
        else:
            sub_chunks = []
            start = 0
            b_len = len(body)
            while start < b_len:
                end = min(start + chunk_size, b_len)
                part = body[start:end].strip()
                if part:
                    sub_chunks.append(part)
                start = end - overlap if end < b_len else end

        for sub in sub_chunks:
            if doc_prefix and h1_title.lower() not in sub[:200].lower():
                final_chunks.append(f"{doc_prefix}{sub}")
            else:
                final_chunks.append(sub)

    return final_chunks
