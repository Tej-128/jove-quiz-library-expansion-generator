import unittest
from unittest.mock import patch

from quiz_generator import LLMRequestError, PermanentLLMRequestError, generate_additional_questions


class GenerationFailureTests(unittest.TestCase):
    def generate(self):
        return generate_additional_questions(
            lesson_id="12345", lesson_title="Example", subject="Example",
            pt_text="", transcript_text="A teaching sentence.", existing_questions=[],
            api_key="test", model="test", enable_ai_accuracy_qa=False,
        )

    def test_permanent_api_failure_is_reported_on_first_attempt(self):
        error = PermanentLLMRequestError("HTTP 401")
        with patch("quiz_generator.call_llm", side_effect=error) as request:
            with self.assertRaisesRegex(PermanentLLMRequestError, "401"):
                self.generate()
            request.assert_called_once()

    def test_rate_limit_survives_generation_retries(self):
        with patch("quiz_generator.call_llm", side_effect=LLMRequestError("HTTP 429")):
            with self.assertRaisesRegex(RuntimeError, "Single Correct=3.*HTTP 429"):
                self.generate()

    def test_malformed_response_is_identifiable(self):
        with patch("quiz_generator.call_llm", return_value="incomplete"):
            with self.assertRaisesRegex(RuntimeError, "did not contain a JSON array"):
                self.generate()

    def test_unrecognized_question_type_is_identifiable(self):
        with patch("quiz_generator.call_llm", return_value='[{"question_type":"unknown"}]'):
            with self.assertRaisesRegex(RuntimeError, "no candidates with a requested question type"):
                self.generate()
