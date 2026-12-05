import unittest
from unittest.mock import MagicMock, patch

from mouse.mchose_g3_v2 import MchoseG3V2


def device_info(product_id=0x418C, path=b"wired", **fields):
    return {
        "vendor_id": 0x3837,
        "product_id": product_id,
        "usage_page": 0xFF01,
        "usage": 0x10,
        "path": path,
        **fields,
    }


def battery_response(battery, charging=0, command=0x30):
    return [0xAA, command] + [0] * 6 + [battery, charging] + [0] * 54


class TestMchoseG3V2(unittest.TestCase):
    def setUp(self):
        self.mouse = MchoseG3V2()
        self.enumerate = self.enterContext(patch("hid.enumerate"))
        self.factory = self.enterContext(patch("hid.device"))
        self.enumerate.return_value = [device_info()]
        self.dev = self.factory.return_value
        self.dev.write.return_value = 65

    def test_prefers_wired_and_reads_raw_percentage(self):
        self.enumerate.return_value = [
            device_info(0x4245, b"receiver"),
            device_info(),
        ]
        self.dev.read.side_effect = [
            battery_response(83, command=0xFA),
            battery_response(53)[:8],
            battery_response(0),
            battery_response(101),
            battery_response(73, charging=1),
        ]

        self.assertEqual(self.mouse.get_battery(), 73)
        self.dev.open_path.assert_called_once_with(b"wired")
        self.dev.write.assert_called_once_with(
            bytes.fromhex("00 55 30 A5 0B 2E 01 01 01") + bytes(56)
        )
        self.dev.close.assert_called_once()
        self.factory.assert_called_once()

    def test_falls_back_to_receiver(self):
        self.enumerate.return_value = [
            device_info(),
            device_info(0x4245, b"receiver"),
        ]
        wired = MagicMock()
        wired.write.return_value = 65
        wired.read.return_value = []
        self.factory.side_effect = [wired, self.dev]
        self.dev.read.return_value = battery_response(1)

        self.assertEqual(self.mouse.get_battery(), 1)
        wired.open_path.assert_called_once_with(b"wired")
        wired.close.assert_called_once()
        self.dev.open_path.assert_called_once_with(b"receiver")
        self.dev.close.assert_called_once()

    def test_filters_other_models_and_hid_collections(self):
        self.enumerate.return_value = [
            device_info(0x4042),
            device_info(vendor_id=0x5253),
            device_info(usage_page=0xFF0B),
            device_info(usage=0x11),
        ]

        with self.assertRaisesRegex(RuntimeError, "Mouse not found"):
            self.mouse.get_battery()
        self.factory.assert_not_called()

    @patch("mouse.mchose_g3_v2.monotonic", side_effect=[10, 10.25, 11])
    def test_unrelated_reports_do_not_extend_deadline(self, _):
        self.dev.read.return_value = battery_response(83, command=0xFA)

        with self.assertRaisesRegex(RuntimeError, "no valid battery response"):
            self.mouse.get_battery()
        self.dev.read.assert_called_once_with(64, timeout_ms=750)
        self.dev.close.assert_called_once()

    def test_short_write_is_not_followed_by_a_read(self):
        self.dev.write.return_value = 64

        with self.assertRaisesRegex(RuntimeError, "Incomplete battery request"):
            self.mouse.get_battery()
        self.dev.read.assert_not_called()
        self.dev.close.assert_called_once()
