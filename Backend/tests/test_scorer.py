import sys
from pathlib import Path
import unittest
from unittest.mock import patch

# Allow importing scorer directly when running tests from repo root or Backend/
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scorer import parse_score, score_article


class TestParseScore(unittest.TestCase):
    def test_valid_single_digits_and_ten(self):
        self.assertEqual(parse_score("1"), 1)
        self.assertEqual(parse_score("7"), 7)
        self.assertEqual(parse_score("10"), 10)

    def test_strips_whitespace_and_newlines(self):
        self.assertEqual(parse_score("  8\n "), 8)

    def test_extracts_score_from_verbose_llm_output(self):
        self.assertEqual(parse_score("Score: 9/10"), 9)
        self.assertEqual(parse_score("I would rate this tool an 8."), 8)

    def test_rejects_unknown_empty_and_none(self):
        self.assertIsNone(parse_score("UNKNOWN"))
        self.assertIsNone(parse_score(""))
        self.assertIsNone(parse_score("   "))
        self.assertIsNone(parse_score(None))

    def test_rejects_out_of_range_and_negative_numbers(self):
        self.assertIsNone(parse_score("0"))
        self.assertIsNone(parse_score("11"))
        self.assertIsNone(parse_score("-5"))
        self.assertIsNone(parse_score("No numbers here"))


class TestScoreArticle(unittest.TestCase):
    @patch("scorer.call_groq", return_value=8)
    def test_handles_missing_summary(self, mock_call_groq):
        result = score_article("New Open-Source AI CLI", None)
        self.assertEqual(result, 8)
        prompt_sent = mock_call_groq.call_args[0][0]
        self.assertIn("No summary provided.", prompt_sent)

    @patch("scorer.call_groq", side_effect=RuntimeError("network down"))
    def test_returns_none_on_unexpected_error(self, _mock_call_groq):
        self.assertIsNone(score_article("Test Title", "Test Summary"))


if __name__ == "__main__":
    unittest.main()
