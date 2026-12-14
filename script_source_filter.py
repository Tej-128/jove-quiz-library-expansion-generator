"""Isolate teaching narration from JoVE Script/Transcript Word documents.

Word numbering is optional. Both structured scripts and clean, unstructured
legacy transcripts are accepted. Administrative metadata is never quiz source.
"""

from __future__ import annotations

import re

from docx import Document
from docx.document import Document as _Document
from docx.oxml.table import CT_Tbl
from docx.oxml.text.paragraph import CT_P
from docx.table import Table, _Cell
from docx.text.paragraph import Paragraph

_SCRIPT_HEADER = re.compile(
    r"^\s*(?:script(?:\s+(?:text|content))?|narration(?:\s+script)?|"
    r"voice[\s-]?over\s+script|transcript)\s*(?::|：|[-–—]|$)",
    flags=re.IGNORECASE,
)
# Within a structured Script section, stop when an administrative section
# begins. References and pronunciation guides can also be Word-numbered.
_ADMIN_SECTION = re.compile(
    r"^\s*(?:references?\s*(?:used|cited)?\s*(?::|\(|$)|bibliography\b|"
    r"sources?\s*(?:used|cited|list)?\s*:|metadata\b|"
    r"pronunciation\s+guide\b|lesson\s+goals?\b|"
    r"learning\s+objectives?\b|keywords?\s*:|summary\s*:|"
    r"word\s+count\b|writer\s*:|author\s*:|chapter\s+title\s*:|"
    r"glossary\b|acknowledg(?:e)?ments?\b|credits\s*:)",
    flags=re.IGNORECASE,
)
# In a clean transcript without a Script heading, these fields are excluded.
_PREAMBLE_FIELD = re.compile(
    r"^\s*(?:writer|author|prepared\s+by|chapter\s+title|lesson\s+title|"
    r"video\s+title|lesson\s+id|word\s+count|lesson)\s*[:：]",
    flags=re.IGNORECASE,
)
_END_SECTION = re.compile(
    r"^\s*(?:references?\s*(?:used|cited)?\s*(?::|\(|$)|bibliography\b|"
    r"sources?\s*(?:used|cited|list)?\s*:|metadata\b|"
    r"pronunciation\s+guide\b|glossary\b|keywords?\s*:|summary\s*:|"
    r"acknowledg(?:e)?ments?\b|credits\s*:)",
    flags=re.IGNORECASE,
)
_GOALS_HEADER = re.compile(r"^\s*(?:lesson\s+goals?|learning\s+objectives?)\s*[:：]?\s*$", re.IGNORECASE)
_TYPED_NUMBER = re.compile(r"^\s*(?:\d{1,3}[.)]|\(\d{1,3}\))\s+(?=\S)")


def _iter_paragraphs(parent):
    """Visit paragraphs and table cells in Word document order."""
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


def clean_unstructured_transcript(text: str) -> str:
    """Conservatively remove admin content from clean DOCX/TXT/CC transcripts.

    A transcript with no admin headings is preserved except for optional typed
    numbering. No numbered-list requirement is imposed.
    """
    teaching: list[str] = []
    in_goals = False
    for line in (text or "").splitlines():
        item = " ".join(line.split()).strip()
        if not item:
            in_goals = False
            continue
        if _GOALS_HEADER.match(item):
            in_goals = True
            continue
        if _END_SECTION.match(item):
            break
        if _PREAMBLE_FIELD.match(item) or _ADMIN_SECTION.match(item):
            continue
        if in_goals:
            continue
        cleaned = _TYPED_NUMBER.sub("", item).strip()
        if cleaned:
            teaching.append(cleaned)
    return "\n".join(teaching)


def extract_script_teaching_docx(path: str) -> tuple[str, bool, str]:
    """Return (teaching_text, has_script_section, error).

    If an explicit Script/Narration/Transcript heading is present, return every
    nonempty teaching paragraph in that section until an administrative heading.
    Otherwise, preserve the old clean-transcript format while removing obvious
    administrative fields. Both paths allow numbered or unnumbered narration.
    """
    try:
        doc = Document(path)
    except Exception as exc:
        return "", False, f"{type(exc).__name__}: {exc}"

    lines = [" ".join(p.text.split()).strip() for p in _iter_paragraphs(doc)]
    teaching: list[str] = []
    started = False
    for line in lines:
        if not started:
            if _SCRIPT_HEADER.match(line):
                started = True
                teaching = []
            continue
        if _ADMIN_SECTION.match(line):
            break
        if line:
            cleaned = _TYPED_NUMBER.sub("", line).strip()
            if cleaned:
                teaching.append(cleaned)

    if started:
        return "\n".join(teaching), True, ""
    return clean_unstructured_transcript("\n".join(lines)), False, ""
