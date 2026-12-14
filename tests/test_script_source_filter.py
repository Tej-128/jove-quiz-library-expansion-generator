"""Offline tests for both numbered and unnumbered JoVE source formats."""
import tempfile
import unittest
from pathlib import Path
from docx import Document
from script_source_filter import extract_script_teaching_docx, clean_unstructured_transcript


class ScriptSourceFilterTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def save(self, doc):
        path = Path(self.tmp.name) / 'sample.docx'
        doc.save(str(path))
        return str(path)

    def extract(self, doc):
        return extract_script_teaching_docx(self.save(doc))

    def test_word_numbered_script_excludes_admin(self):
        doc = Document()
        doc.add_paragraph('Writer: Example Author')
        doc.add_paragraph('Lesson goals:')
        doc.add_paragraph('Name a sequence.', style='List Number')
        doc.add_paragraph('Script: Geometric Sequences')
        doc.add_paragraph('Each term has a fixed common ratio.', style='List Number')
        doc.add_paragraph('The sequence 2, 4, 8 doubles each time.', style='List Number')
        doc.add_paragraph('References used:')
        doc.add_paragraph('Reference about sequences.', style='List Number')
        doc.add_paragraph('Metadata')
        doc.add_paragraph('Keywords: sequence')
        self.assertEqual(self.extract(doc), (
            'Each term has a fixed common ratio.\nThe sequence 2, 4, 8 doubles each time.', True, ''
        ))

    def test_mixed_numbered_and_unnumbered_teaching_sentences(self):
        doc = Document()
        doc.add_paragraph('Script: Multiplication')
        doc.add_paragraph('1. The first fact.')
        doc.add_paragraph('This teaching sentence is unnumbered.')
        doc.add_paragraph('2) The second fact.')
        doc.add_paragraph('References used (list all sources):')
        doc.add_paragraph('3. A hidden reference.')
        self.assertEqual(self.extract(doc), (
            'The first fact.\nThis teaching sentence is unnumbered.\nThe second fact.', True, ''
        ))

    def test_entirely_unnumbered_structured_script(self):
        doc = Document()
        doc.add_paragraph('Script: Linear Equations')
        doc.add_paragraph('A linear equation describes a relationship between variables.')
        doc.add_paragraph('Solving an equation means finding a value that makes it true.')
        doc.add_paragraph('References')
        doc.add_paragraph('A mathematics textbook.')
        self.assertEqual(self.extract(doc), (
            'A linear equation describes a relationship between variables.\n'
            'Solving an equation means finding a value that makes it true.', True, ''
        ))

    def test_script_inside_table(self):
        doc = Document()
        doc.add_paragraph('Script: Exponents')
        table = doc.add_table(rows=1, cols=1)
        table.cell(0, 0).text = 'An exponent shows repeated multiplication.'
        doc.add_paragraph('Metadata')
        doc.add_paragraph('Summary: a note')
        self.assertEqual(self.extract(doc), (
            'An exponent shows repeated multiplication.', True, ''
        ))

    def test_plain_narration_heading(self):
        doc = Document()
        doc.add_paragraph('Narration:')
        doc.add_paragraph('The area of a rectangle is length times width.')
        doc.add_paragraph('Pronunciation Guide:')
        doc.add_paragraph('Rectangle — rec-TANG-gul')
        self.assertEqual(self.extract(doc), (
            'The area of a rectangle is length times width.', True, ''
        ))

    def test_empty_script_is_flagged_not_filled_from_references(self):
        doc = Document()
        doc.add_paragraph('Writer: Example Author')
        doc.add_paragraph('Script: Multiplication of Matrices')
        doc.add_paragraph('', style='List Number')
        doc.add_paragraph('References used:')
        doc.add_paragraph('1. A reference')
        self.assertEqual(self.extract(doc), ('', True, ''))

    def test_clean_legacy_transcript_kept_without_heading(self):
        doc = Document()
        doc.add_paragraph('The cost of capital includes debt and equity.')
        doc.add_paragraph('Investors expect a return on their capital.')
        self.assertEqual(self.extract(doc), (
            'The cost of capital includes debt and equity.\n'
            'Investors expect a return on their capital.', False, ''
        ))

    def test_legacy_transcript_admin_fields_filtered(self):
        doc = Document()
        doc.add_paragraph('Chapter Title: Cost of Capital')
        doc.add_paragraph('Writer: Example Author')
        doc.add_paragraph('The cost of capital is the return investors require.')
        doc.add_paragraph('References used:')
        doc.add_paragraph('Financial Management Textbook, 2015.')
        self.assertEqual(self.extract(doc), (
            'The cost of capital is the return investors require.', False, ''
        ))

    def test_unstructured_plain_text_no_metadata(self):
        text = 'A geometric sequence has a common ratio.\nThe next term is found by multiplication.'
        self.assertEqual(clean_unstructured_transcript(text), text)

    def test_unstructured_plain_text_with_metadata(self):
        text = 'Writer: Person\n1. A ratio compares two quantities.\nReferences used:\nMath textbook'
        self.assertEqual(clean_unstructured_transcript(text), 'A ratio compares two quantities.')

    def test_metadata_only_legacy_doc_is_empty(self):
        doc = Document()
        doc.add_paragraph('Writer: Example Author')
        doc.add_paragraph('References used:')
        doc.add_paragraph('Textbook')
        doc.add_paragraph('Metadata')
        self.assertEqual(self.extract(doc), ('', False, ''))


if __name__ == '__main__':
    unittest.main()
