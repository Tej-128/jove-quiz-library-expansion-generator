"""Extract teaching narration from structured JoVE Script DOCX files.

Numbered and unnumbered narration are equally valid. Only section boundaries,
not Word list formatting, determine which paragraphs are educational source.
Unstructured legacy transcripts are handled by the existing transcript reader.
"""

from __future__ import annotations

import re

from docx import Document
from docx.document import Document as _Document
from docx.oxml.table import CT_Tbl
from docx.oxml.text.paragraph import CT_P
from docx.table import Table, _Cell
from docx.text.paragraph import Paragraph

# Keep a narrow heading match: ordinary narration mentioning a script must not
# accidentally change the extraction state.
_SCRIPT_HEADER = re.compile(
    r"^\s*(?:script(?:\s+(?:text|content))?|narration(?:\s+script)?|"
    r"voice[\s-]?over\s+script|transcript)\s*(?::|：|$)",
    flags=re.IGNORECASE,
)
_ADMIN_SECTION = re.compile(
    r"^\s*(?:references?\b|bibliography\b|sources?\s*(?:used|cited|list)?\s*:|"
    r"metadata\b|pronunciation\s+guide\b|lesson\s+goals?\b|"
    r"learning\s+objectives?\b|keywords?\s*:|summary\s*:|"
    r"word\s+count\b|writer\s*:|author\s*:|chapter\s+title\s*:|"
    r"glossary\b|acknowledg(?:e)?ments?\b|credits\s*:)",
    flags=re.IGNORECASE,
)
_TYPED_NUMBER = re.compile(r"^\s*(?:\d{1,3}[.)]|\(\d{1,3}\))\s+(?=\S)")


def _iter_paragraphs(parent):
    """Visit DOCX paragraphs and table cells in document order."""
    if isinstance(parent, _Document):
        element = parent.element.body
    elif isinstance(parent, _Cell):
        element = parent._tc
    else:
        raise TypeError("parent must be a Word document or table cell")

    for child in element.iterchildren():
        if isinstance(child, CT_P):
            yield Paragraph(child, parent)
        elif isinstance(child, CT_Tbl):
            table = Table(child, parent)
            for row in table.rows:
                for cell in row.cells:
                    yield from _iter_paragraphs(cell)


def extract_script_teaching_docx(path: str) -> tuple[str, bool, str]:
    """Return (teaching_text, has_script_section, error).

    For a structured script, extract *every* nonempty teaching paragraph between
    the Script heading and the next administrative section. Word auto-numbering,
    typed numbering and completely unnumbered paragraphs are all accepted.
    A truly empty Script section returns ('', True, ''). Documents without an
    identifiable Script heading return ('', False, '') for legacy handling.
    """
    try:
        doc = Document(path)
    except Exception as exc:
        return "", False, f"{type(exc).__name__}: {exc}"

    inside_script = False
    has_script_section = False
    teaching: list[str] = []

    for paragraph in _iter_paragraphs(doc):
        text = " ".join(paragraph.text.split()).strip()
        if not inside_script:
            if _SCRIPT_HEADER.match(text):
                inside_script = True
                has_script_section = True
            continue

        # Stop on administrative headings even if Word applied list numbering
        # to them. Never treat references/metadata as lesson narration.
        if _ADMIN_SECTION.match(text):
            break
        if text:
            cleaned = _TYPED_NUMBER.sub("", text).strip()
            if cleaned:
                teaching.append(cleaned)

    return "\n".join(teaching), has_script_section, ""
