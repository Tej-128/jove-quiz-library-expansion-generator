"""Conservative extraction of numbered teaching text from JoVE Script DOCX files.

Plain transcript DOCX files without a Script section remain untouched by callers.
Only numbered text inside the Script section is eligible for quiz generation.
"""

from __future__ import annotations

import re
from docx import Document

_SCRIPT_HEADER = re.compile(r"^\s*script\s*(?::|：|$)", flags=re.IGNORECASE)
_SCRIPT_END = re.compile(
    r"^\s*(?:references?\s*(?:used|cited)?\b|bibliography\b|metadata\b|"
    r"pronunciation\s+guide\b|lesson\s+goals?\b|keywords?\s*:|"
    r"word\s+count\b|writer\s*:|chapter\s+title\s*:)",
    flags=re.IGNORECASE,
)
_TYPED_NUMBER = re.compile(r"^\s*(?:\d{1,3}[.)]|\(\d{1,3}\))\s+(?=\S)")


def _word_numbered(paragraph) -> bool:
    """Check list-numbering metadata, including numbering inherited from styles."""
    ppr = paragraph._p.pPr
    if ppr is not None and ppr.numPr is not None:
        return True
    style = paragraph.style
    visited = set()
    while style is not None and style.style_id not in visited:
        visited.add(style.style_id)
        if style.name.lower().startswith(("list number", "numbered")):
            return True
        style_ppr = style.element.pPr
        if style_ppr is not None and style_ppr.numPr is not None:
            return True
        style = style.base_style
    return False


def extract_numbered_script_docx(path: str) -> tuple[str, bool, str]:
    """Return (teaching_text, has_script_section, error).

    A structured Script with zero numbered teaching paragraphs returns
    ('', True, ''), so callers can flag it without making up questions.
    Older clean transcripts return ('', False, '') and use the legacy reader.
    """
    try:
        doc = Document(path)
    except Exception as exc:
        return "", False, f"{type(exc).__name__}: {exc}"

    in_script = False
    has_script_section = False
    teaching: list[str] = []

    for paragraph in doc.paragraphs:
        text = " ".join(paragraph.text.split()).strip()
        if not in_script:
            if _SCRIPT_HEADER.match(text):
                in_script = True
                has_script_section = True
            continue

        # Check section boundaries before numbering to avoid references and
        # pronunciation lists that also use Word list formatting.
        if _SCRIPT_END.match(text):
            break
        if not text:
            continue
        if _word_numbered(paragraph) or _TYPED_NUMBER.match(text):
            teaching.append(_TYPED_NUMBER.sub("", text).strip())

    return "\n".join(teaching), has_script_section, ""
