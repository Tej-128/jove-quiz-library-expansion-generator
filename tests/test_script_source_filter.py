"""Offline source-extraction regression tests (no AI requests)."""

import tempfile
import unittest
from pathlib import Path

from docx import Document
from script_source_filter import extract_numbered_script_docx


class ScriptSourceFilterTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def save(self, doc):
        path = Path(self.tmp.name) / "sample.docx"
        doc.save(str(path))
        return str(path)

    def test_structured_script_excludes_admin_sections(self):
        doc = Document()
        doc.add_paragraph("Writer: Example Author")
        doc.add_paragraph("Lesson goals:")
        doc.add_paragraph("Identify a sequence.", style="List Number")
        doc.add_paragraph("Script: Geometric Sequences")
        doc.add_paragraph("Each term has a fixed common ratio.", style="List Number")
        doc.add_paragraph("A sequence can be 2, 4, 8.", style="List Number")
        doc.add_paragraph("References used:")
        doc.add_paragraph("A reference item.", style="List Number")
        doc.add_paragraph("Metadata")
        doc.add_paragraph("Keywords: sequence, series")
        text, structured, error = extract_numbered_script_docx(self.save(doc))
        self.assertTrue(structured)
        self.assertFalse(error)
        self.assertEqual(text.splitlines(), [
            "Each term has a fixed common ratio.",
            "A sequence can be 2, 4, 8.",
        ])

    def test_typed_numbering(self):
        doc = Document()
        doc.add_paragraph("Script: Multiplication")
        doc.add_paragraph("1. The first fact.")
        doc.add_paragraph("2) The second fact.")
        doc.add_paragraph("An unnumbered draft must be excluded.")
        doc.add_paragraph("References used (list all sources):")
        doc.add_paragraph("3. A reference item.")
        text, structured, error = extract_numbered_script_docx(self.save(doc))
        self.assertTrue(structured)
        self.assertFalse(error)
        self.assertEqual(text.splitlines(), ["The first fact.", "The second fact."])

    def test_empty_numbered_script(self):
        doc = Document()
        doc.add_paragraph("Writer: Example Author")
        doc.add_paragraph("Script: Multiplication of Matrices")
        doc.add_paragraph("", style="List Number")
        doc.add_paragraph("References used:")
        doc.add_paragraph("1. A reference item")
        self.assertEqual(extract_numbered_script_docx(self.save(doc)), ("", True, ""))

    def test_legacy_clean_transcript_unchanged(self):
        doc = Document()
        doc.add_paragraph("The cost of capital includes equity and debt.")
        doc.add_paragraph("Managers compare returns with cost of capital.")
        self.assertEqual(extract_numbered_script_docx(self.save(doc)), ("", False, ""))


if __name__ == "__main__":
    unittest.main()
