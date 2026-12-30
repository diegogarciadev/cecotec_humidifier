"""Unit tests for BLECoordinator notification parsing, without HA/Bleak imports.
Place in repository tests/ and run: python3 -m unittest discover -s tests -v
"""
import ast
import logging
import math
import unittest
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[1] / "custom_components/cecotec_humidifier/coordinator.py"


def load_handler():
    tree = ast.parse(SOURCE.read_text(encoding="utf-8"), filename=str(SOURCE))
    cls = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == "BLECoordinator")
    method = next(n for n in cls.body if isinstance(n, ast.FunctionDef) and n.name == "_notification_handler")
    namespace = {
        "_LOGGER": logging.getLogger("cecotec_notification_test"),
        "math": math,
        "DEVICE_FAN_MODE_LOW": "low",
        "DEVICE_FAN_MODE_MEDIUM": "medium",
        "DEVICE_FAN_MODE_HIGH": "high",
        "DEVICE_LIGHT_COLORS": {"00": "red", "01": "pink", "02": "blue", "03": "cyan", "04": "green", "05": "yellow", "06": "white"},
        "LIGHT_PRESET_RGB": {"00": (255, 0, 0), "01": (255, 0, 255), "02": (0, 0, 255), "03": (0, 255, 255), "04": (0, 255, 0), "05": (255, 255, 0), "06": (255, 255, 255)},
        "DEVICE_LIGHT_EFFECT_CHANGING": "changing",
    }
    exec(compile(ast.Module(body=[method], type_ignores=[]), str(SOURCE), "exec"), namespace)
    return namespace["_notification_handler"]


class FakeCoordinator:
    _notification_handler = load_handler()

    def __init__(self):
        self._fan_on = False
        self._remaining_timer_minutes = 0
        self._timer_hours = None
        self._continuous = True
        self._preset_mode = "low"
        self._light_on = False
        self._rgb_color = (255, 255, 255)
        self._brightness = 255
        self._effect = None
        self._light_selection = None
        self.updates = 0

    def update_state(self):
        self.updates += 1

    def receive(self, packet):
        self._notification_handler(None, bytearray.fromhex(packet))


class NotificationTests(unittest.TestCase):
    def setUp(self):
        self.c = FakeCoordinator()

    def test_fog_on_low_continuous_59_minutes(self):
        self.c.receive("BBF501003B010101000000C8")
        self.assertTrue(self.c._fan_on)
        self.assertEqual(self.c._remaining_timer_minutes, 59)
        self.assertEqual(self.c._timer_hours, 1)
        self.assertTrue(self.c._continuous)
        self.assertEqual(self.c._preset_mode, "low")
        self.assertEqual(self.c.updates, 1)

    def test_fog_medium_continuous_59_minutes(self):
        self.c.receive("BBF501003B010201020000C9")
        self.assertTrue(self.c._fan_on)
        self.assertEqual(self.c._remaining_timer_minutes, 59)
        self.assertTrue(self.c._continuous)
        self.assertEqual(self.c._preset_mode, "medium")

    def test_fog_intermitent_mode(self):
        self.c.receive("BBF501003B020201020000C9")
        self.assertTrue(self.c._fan_on)
        self.assertEqual(self.c._remaining_timer_minutes, 59)
        self.assertFalse(self.c._continuous)
        self.assertEqual(self.c._preset_mode, "medium")

    def test_fog_off_zero_timer(self):
        self.c._fan_on = True
        self.c._timer_hours = 3
        self.c.receive("BBF5000000000000000000BB")
        self.assertFalse(self.c._fan_on)
        self.assertEqual(self.c._remaining_timer_minutes, 0)
        self.assertIsNone(self.c._timer_hours)

    def test_fog_rounds_partial_hours_up(self):
        self.c.receive("BBF501003D01010100000000")
        self.assertEqual(self.c._remaining_timer_minutes, 61)
        self.assertEqual(self.c._timer_hours, 2)

    def test_short_packet_ignored(self):
        self.c.receive("BBF50100")
        self.assertEqual(self.c.updates, 0)
        self.assertFalse(self.c._fan_on)

    def test_unknown_notification_ignored(self):
        self.c.receive("BBEE01000000000000000000")
        self.assertEqual(self.c.updates, 0)
        self.assertFalse(self.c._fan_on)

    def test_unknown_fog_mode_preserves_previous(self):
        self.c._preset_mode = "high"
        self.c._continuous = False
        self.c.receive("BBF501000000FF0900000000")
        self.assertEqual(self.c._preset_mode, "high")
        self.assertFalse(self.c._continuous)


if __name__ == "__main__":
    unittest.main()
