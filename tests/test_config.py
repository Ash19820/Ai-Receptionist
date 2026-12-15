from dataclasses import replace
import math
import unittest

from ai_receptionist.config import Settings


class SettingsValidationTests(unittest.TestCase):
    def test_rejects_non_finite_timing_values(self):
        for field in (
            "end_silence_seconds",
            "max_utterance_seconds",
            "partial_transcription_interval",
            "partial_transcription_min_seconds",
            "llm_timeout_seconds",
        ):
            for value in (math.nan, math.inf, -math.inf):
                with self.subTest(field=field, value=value):
                    with self.assertRaisesRegex(ValueError, field):
                        replace(Settings(), **{field: value})

    def test_rejects_out_of_range_capture_and_answer_settings(self):
        invalid_settings = (
            {"end_silence_seconds": 0.0},
            {"max_utterance_seconds": 121.0},
            {"partial_transcription_interval": 31.0},
            {"partial_transcription_min_seconds": 2.0, "max_utterance_seconds": 1.0},
            {"max_answer_tokens": 513},
            {"callback_message_retention_days": 0},
        )
        for changes in invalid_settings:
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                replace(Settings(), **changes)


if __name__ == "__main__":
    unittest.main()
