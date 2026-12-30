"""Regression tests for Cecotec BBF9 light notifications.

Place alongside test_coordinator_notifications.py in tests/.
Run: python3 -m unittest discover -s tests -v
"""
import unittest
from test_coordinator_notifications import FakeCoordinator


class LightNotificationTests(unittest.TestCase):
    def setUp(self):
        self.c = FakeCoordinator()

    def test_red_preset(self):
        self.c._light_selection = "preset"
        self.c.receive("BBF901FF000000FF0000001C")
        self.assertTrue(self.c._light_on)
        self.assertEqual(self.c._rgb_color, (255, 0, 0))
        self.assertEqual(self.c._brightness, 255)
        self.assertEqual(self.c._effect, "red")
        self.assertEqual(self.c.updates, 1)

    def test_blue_preset(self):
        self.c._light_selection = "preset"
        self.c.receive("BBF9010000FF00FF020000D8")
        self.assertEqual(self.c._rgb_color, (0, 0, 255))
        self.assertEqual(self.c._effect, "blue")

    def test_yellow_preset(self):
        self.c._light_selection = "preset"
        self.c.receive("BBF901FFFF0000FF0500002F")
        self.assertEqual(self.c._rgb_color, (255, 255, 0))
        self.assertEqual(self.c._effect, "yellow")

    def test_custom_rgb_does_not_restore_stale_green(self):
        self.c._light_selection = "rgb"
        self.c.receive("BBF901FFEC9100ED04000081")
        self.assertTrue(self.c._light_on)
        self.assertEqual(self.c._rgb_color, (255, 236, 145))
        self.assertEqual(self.c._brightness, 237)
        self.assertIsNone(self.c._effect)

    def test_unknown_origin_with_mismatched_rgb_has_no_effect(self):
        # Simulates a fresh coordinator after Home Assistant restart.
        self.c._light_selection = None
        self.c.receive("BBF901FFEC9100ED04000081")
        self.assertIsNone(self.c._effect)
        self.assertEqual(self.c._rgb_color, (255, 236, 145))

    def test_custom_rgb_exactly_matches_preset_still_has_no_effect(self):
        self.c._light_selection = "rgb"
        self.c.receive("BBF9010000FF00FF020000D8")
        self.assertIsNone(self.c._effect)

    def test_brightness_change_preserves_preset(self):
        self.c._light_selection = "preset"
        self.c.receive("BBF901FFFF0000FF0500002F")
        self.c.receive("BBF901FFFF00005E05000009")
        self.assertEqual(self.c._brightness, 94)
        self.assertEqual(self.c._effect, "yellow")
        self.assertEqual(self.c.updates, 2)

    def test_changing_mode(self):
        self.c._light_selection = "changing"
        self.c.receive("BBF901FF000201FF000000BF")
        self.assertTrue(self.c._light_on)
        self.assertEqual(self.c._effect, "changing")
        self.assertEqual(self.c._rgb_color, (255, 255, 255))

    def test_changing_mode_restored_after_restart(self):
        self.c._light_selection = None
        self.c.receive("BBF9013C00FF01FF01000032")
        self.assertEqual(self.c._effect, "changing")

    def test_light_off_clears_active_effect(self):
        self.c._light_selection = "preset"
        self.c.receive("BBF901FF000000FF0000001C")
        self.c.receive("BBF900FF000000FF000000B8")
        self.assertFalse(self.c._light_on)
        self.assertIsNone(self.c._effect)
        self.assertEqual(self.c._light_selection, "preset")

    def test_light_on_after_off_recovers_preset(self):
        self.c._light_selection = "preset"
        self.c.receive("BBF900FF000000FF000000B8")
        self.c.receive("BBF901FF000000FF0000001C")
        self.assertTrue(self.c._light_on)
        self.assertEqual(self.c._effect, "red")

    def test_unknown_sequence_has_no_effect(self):
        self.c._light_selection = None
        self.c.receive("BBF90111223300FF09000000")
        self.assertEqual(self.c._rgb_color, (17, 34, 51))
        self.assertIsNone(self.c._effect)

    def test_unhandled_light_mode_has_no_effect(self):
        self.c.receive("BBF901FF000003FF00000000")
        self.assertTrue(self.c._light_on)
        self.assertIsNone(self.c._effect)

    def test_incomplete_bbf9_does_not_change_state(self):
        self.c.receive("BBF901FF")
        self.assertFalse(self.c._light_on)
        self.assertIsNone(self.c._effect)
        self.assertEqual(self.c.updates, 0)


if __name__ == "__main__":
    unittest.main()
