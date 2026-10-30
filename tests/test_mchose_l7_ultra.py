import unittest
from unittest.mock import MagicMock, call, patch

from mouse.mchose_l7_ultra import MchoseL7Ultra


def device_info(vendor_id=0x5253, product_id=0x1020, path=b"receiver", **fields):
    return {
        "vendor_id": vendor_id,
        "product_id": product_id,
        "usage_page": 0xFF01,
        "interface_number": 2,
        "path": path,
        **fields,
    }


def battery_response(
    battery=73, vendor_id=0x5253, product_id=0x00B1, flags=0x09, charging=0
):
    payload = (
        vendor_id.to_bytes(2, "little")
        + product_id.to_bytes(2, "little")
        + bytes([5, 12, 2, 1, flags, battery, charging])
    )
    return [0x11, 0xF9] + [value ^ 0xFF for value in payload] + [0xFF] * 8


class TestMchoseL7Ultra(unittest.TestCase):
    def setUp(self):
        self.mouse = MchoseL7Ultra()
        self.mock_enumerate = self.enterContext(patch("hid.enumerate"))
        self.mock_factory = self.enterContext(patch("hid.device"))
        self.mock_sleep = self.enterContext(patch("mouse.mchose_l7_ultra.sleep"))
        self.mock_enumerate.return_value = [device_info()]
        self.dev = self.mock_factory.return_value
        self.dev.send_feature_report.return_value = 21
        self.dev.get_feature_report.return_value = battery_response()

    def test_name(self):
        self.assertEqual(str(self.mouse), "MCHOSE L7 Ultra / Ultra+")

    def test_all_ultra_variants_and_links(self):
        for vendor_id in (0x5253, 0x3837):
            for model_id in (0x00B1, 0x4016):
                for host_id in (model_id, 0x1020, 0x1021):
                    with self.subTest(vendor=vendor_id, model=model_id, host=host_id):
                        self.dev.reset_mock()
                        self.mock_enumerate.return_value = [
                            device_info(
                                vendor_id=vendor_id,
                                product_id=host_id,
                                interface_number=-1,
                            )
                        ]
                        self.dev.get_feature_report.return_value = battery_response(
                            vendor_id=vendor_id,
                            product_id=model_id,
                            flags=0 if host_id == model_id else 0x09,
                        )

                        self.assertEqual(self.mouse.get_battery(), 73)

                        self.dev.open_path.assert_called_once_with(b"receiver")
                        self.dev.send_feature_report.assert_called_once_with(
                            b"\x11\xf9" + b"\xff" * 19
                        )
                        self.dev.get_feature_report.assert_called_once_with(0x11, 21)
                        self.dev.write.assert_not_called()
                        self.dev.close.assert_called_once()

    def test_percentages_are_not_scaled(self):
        for battery in (0, 1, 5, 10, 11, 99, 100):
            for charging in (0, 1):
                with self.subTest(battery=battery, charging=charging):
                    response = battery_response(battery=battery, charging=charging)
                    self.assertEqual(
                        self.mouse._parse_battery_response(response), battery
                    )
                    self.assertEqual(
                        self.mouse._parse_battery_response(bytes(response)), battery
                    )

    def test_rejects_malformed_or_unrelated_responses(self):
        valid = battery_response()
        responses = [
            [],
            valid[:12],
            [0x12] + valid[1:],
            [0x11, 0xFC] + valid[2:],
            [0x11, 0x06] + valid[2:],
            list(b"\x11\xf9" + b"\xff" * 19),
            [0] * 21,
            [0xFF] * 21,
            battery_response(vendor_id=0),
            battery_response(vendor_id=0x1234),
            battery_response(product_id=0),
            battery_response(product_id=0x00B0),
            battery_response(product_id=0x0031),
            battery_response(battery=101),
            battery_response(battery=255),
            battery_response(flags=0x01),
        ]
        for response in responses:
            with self.subTest(response=response):
                self.assertIsNone(self.mouse._parse_battery_response(response))

    def test_filters_unrelated_devices_and_update_collection(self):
        self.mock_enumerate.return_value = [
            device_info(vendor_id=0x1234),
            device_info(product_id=0x00B0),
            device_info(product_id=0x1014),
            device_info(usage_page=0xFF0B),
            device_info(usage_page=0x0001),
        ]

        with self.assertRaisesRegex(RuntimeError, "^Mouse not found$"):
            self.mouse.get_battery()

        self.mock_factory.assert_not_called()

    def test_no_device(self):
        self.mock_enumerate.return_value = []
        with self.assertRaisesRegex(RuntimeError, "^Mouse not found$"):
            self.mouse.get_battery()
        self.mock_factory.assert_not_called()

    def test_reissues_request_for_delayed_response(self):
        self.dev.get_feature_report.side_effect = [
            [],
            list(b"\x11\xf9" + b"\xff" * 19),
            battery_response(),
        ]

        self.assertEqual(self.mouse.get_battery(), 73)

        self.assertEqual(self.dev.send_feature_report.call_count, 3)
        self.assertEqual(self.dev.get_feature_report.call_count, 3)
        self.assertEqual(self.mock_sleep.call_args_list, [call(0.1)] * 3)
        self.dev.close.assert_called_once()

    def test_retries_are_bounded(self):
        self.dev.get_feature_report.return_value = []
        with self.assertRaisesRegex(RuntimeError, "Battery response not found"):
            self.mouse.get_battery()
        self.assertEqual(self.dev.send_feature_report.call_count, 6)
        self.assertEqual(self.dev.get_feature_report.call_count, 6)
        self.dev.close.assert_called_once()

    def test_prefers_wired_mouse_to_idle_receiver(self):
        self.mock_enumerate.return_value = [
            device_info(path=b"idle_receiver"),
            device_info(product_id=0x4016, vendor_id=0x3837, path=b"wired"),
        ]
        self.dev.get_feature_report.return_value = battery_response(
            product_id=0x4016, vendor_id=0x3837, flags=0, charging=1
        )

        self.assertEqual(self.mouse.get_battery(), 73)

        self.dev.open_path.assert_called_once_with(b"wired")
        self.mock_factory.assert_called_once()

    def test_skips_receiver_paired_to_another_model(self):
        self.mock_enumerate.return_value = [
            device_info(path=b"other_mouse"),
            device_info(product_id=0x1021, path=b"ultra_receiver"),
        ]
        other = MagicMock()
        other.send_feature_report.return_value = 21
        other.get_feature_report.return_value = battery_response(product_id=0x0031)
        self.mock_factory.side_effect = [other, self.dev]

        self.assertEqual(self.mouse.get_battery(), 73)

        other.open_path.assert_called_once_with(b"other_mouse")
        self.assertEqual(other.get_feature_report.call_count, 6)
        self.dev.open_path.assert_called_once_with(b"ultra_receiver")
        other.close.assert_called_once()
        self.dev.close.assert_called_once()

    def test_skips_inaccessible_device(self):
        self.mock_enumerate.return_value = [
            device_info(path=b"inaccessible"),
            device_info(path=b"available"),
        ]
        inaccessible = MagicMock()
        inaccessible.open_path.side_effect = OSError("Access denied")
        self.mock_factory.side_effect = [inaccessible, self.dev]

        self.assertEqual(self.mouse.get_battery(), 73)

        self.dev.open_path.assert_called_once_with(b"available")
        inaccessible.close.assert_called_once()
        self.dev.close.assert_called_once()

    def test_idle_receiver_does_not_hide_active_receiver(self):
        self.mock_enumerate.return_value = [
            device_info(path=b"idle"),
            device_info(product_id=0x1021, path=b"active"),
        ]
        idle = MagicMock()
        idle.send_feature_report.return_value = 21
        idle.get_feature_report.return_value = battery_response(flags=0x01)
        self.mock_factory.side_effect = [idle, self.dev]

        self.assertEqual(self.mouse.get_battery(), 73)

        self.assertEqual(idle.get_feature_report.call_count, 6)
        self.dev.open_path.assert_called_once_with(b"active")
        idle.close.assert_called_once()
        self.dev.close.assert_called_once()

    def test_reports_hid_errors_and_closes_device(self):
        for operation in ("open_path", "send_feature_report", "get_feature_report"):
            with self.subTest(operation=operation):
                dev = MagicMock()
                dev.send_feature_report.return_value = 21
                getattr(dev, operation).side_effect = OSError("HID failure")
                self.mock_factory.return_value = dev

                with self.assertRaisesRegex(RuntimeError, "HID failure"):
                    self.mouse.get_battery()

                dev.close.assert_called_once()

    def test_reports_incomplete_request(self):
        self.dev.send_feature_report.return_value = 20
        with self.assertRaisesRegex(RuntimeError, "Incomplete battery request"):
            self.mouse.get_battery()
        self.dev.get_feature_report.assert_not_called()
        self.dev.close.assert_called_once()

    def test_deduplicates_paths(self):
        self.mock_enumerate.return_value = [device_info(), device_info()]
        self.dev.get_feature_report.return_value = []
        with self.assertRaisesRegex(RuntimeError, "Battery response not found"):
            self.mouse.get_battery()
        self.mock_factory.assert_called_once()
        self.dev.close.assert_called_once()
