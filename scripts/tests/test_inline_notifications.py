"""Compile-time UI feature stripping for the no-PSRAM firmware profile."""
import os
import sys
import unittest

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from inline_web import strip_notifications  # noqa: E402


class StripNotificationsTest(unittest.TestCase):
    def test_removes_multiple_marked_blocks_for_each_source_type(self):
        source = (
            "before\n"
            "<!-- NUT_NOTIFICATIONS_BEGIN -->html<!-- NUT_NOTIFICATIONS_END -->\n"
            "// NUT_NOTIFICATIONS_BEGIN\njs\n// NUT_NOTIFICATIONS_END\n"
            "/* NUT_NOTIFICATIONS_BEGIN */css/* NUT_NOTIFICATIONS_END */\n"
            "<!-- NUT_NOTIFICATIONS_BEGIN -->again<!-- NUT_NOTIFICATIONS_END -->\n"
            "after"
        )
        self.assertEqual("before\n\n\n\n\nafter", strip_notifications(source))

    def test_preserves_source_without_feature_markers(self):
        source = "const value = 1;\n"
        self.assertEqual(source, strip_notifications(source))


if __name__ == "__main__":
    unittest.main()
