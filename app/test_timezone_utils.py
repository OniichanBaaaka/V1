import unittest
from datetime import timezone, timedelta
from timezone_utils import (
    resolve_timezone, set_active_timezone, get_active_timezone,
    get_timezone_display, TIMEZONE_CHOICES
)
from reset_watch import local_time
from i18n import set_language, LANG_VI, LANG_EN, LANG_ZH


class TimezoneUtilsTests(unittest.TestCase):
    def setUp(self):
        self._orig_tz = get_active_timezone()
        set_language(LANG_ZH)

    def tearDown(self):
        set_active_timezone("UTC+8")
        set_language(LANG_ZH)

    def test_choices_contain_system_and_utc_offsets(self):
        keys = [c[0] for c in TIMEZONE_CHOICES]
        self.assertIn("system", keys)
        self.assertIn("UTC+7", keys)
        self.assertIn("UTC+8", keys)
        self.assertIn("UTC+0", keys)
        self.assertIn("UTC-5", keys)

    def test_resolve_timezone(self):
        tz7 = resolve_timezone("UTC+7")
        self.assertEqual(tz7.utcoffset(None), timedelta(hours=7))

        tz8 = resolve_timezone("UTC+8")
        self.assertEqual(tz8.utcoffset(None), timedelta(hours=8))

        tz_neg = resolve_timezone("UTC-5")
        self.assertEqual(tz_neg.utcoffset(None), timedelta(hours=-5))

        tz_half = resolve_timezone("UTC+5:30")
        self.assertEqual(tz_half.utcoffset(None), timedelta(hours=5, minutes=30))

        stz = resolve_timezone("system")
        self.assertIsNotNone(stz)

    def test_local_time_with_timezones(self):
        date = '2026-10-18T07:00:00Z'
        # In UTC+8 it should be 15:00
        set_active_timezone("UTC+8")
        self.assertEqual(local_time(date), '10/18 15:00')

        # In UTC+7 (Vietnam) it should be 14:00
        set_active_timezone("UTC+7")
        self.assertEqual(local_time(date), '10/18 14:00')

        # In UTC-5 it should be 02:00
        set_active_timezone("UTC-5")
        self.assertEqual(local_time(date), '10/18 02:00')

    def test_timezone_display_labels(self):
        set_active_timezone("UTC+8")
        set_language(LANG_ZH)
        self.assertEqual(get_timezone_display(), "（北京时间）")

        set_language(LANG_VI)
        self.assertEqual(get_timezone_display(), " (Giờ Bắc Kinh)")

        set_active_timezone("UTC+7")
        set_language(LANG_VI)
        self.assertEqual(get_timezone_display(), " (Giờ Việt Nam UTC+7)")

        set_language(LANG_EN)
        self.assertEqual(get_timezone_display(), " (Vietnam Time UTC+7)")

        # Test arbitrary timezones (e.g. UTC-10, UTC-5) across all languages
        set_active_timezone("UTC-10")
        set_language(LANG_ZH)
        self.assertEqual(get_timezone_display(), "（UTC-10）")
        set_language(LANG_EN)
        self.assertEqual(get_timezone_display(), " (UTC-10)")
        set_language(LANG_VI)
        self.assertEqual(get_timezone_display(), " (UTC-10)")

        set_active_timezone("UTC-5")
        set_language(LANG_ZH)
        self.assertEqual(get_timezone_display(), "（UTC-5）")
        set_language(LANG_EN)
        self.assertEqual(get_timezone_display(), " (UTC-5)")
        set_language(LANG_VI)
        self.assertEqual(get_timezone_display(), " (UTC-5)")

        set_active_timezone("system")
        set_language(LANG_ZH)
        self.assertTrue(get_timezone_display().startswith("（系统"))
        set_language(LANG_EN)
        self.assertTrue(get_timezone_display().startswith(" (System"))
        set_language(LANG_VI)
        self.assertTrue(get_timezone_display().startswith(" (Hệ thống"))


if __name__ == '__main__':
    unittest.main()
