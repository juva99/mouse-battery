import unittest
from unittest.mock import patch, MagicMock
import sys
from pathlib import Path

# Add parent directory to path in a more robust way
sys.path.insert(0, str(Path(__file__).parent.parent))

from mouse import models, MouseAbstract
from mouse.ipi_float import IPIFloat
from mouse.no_mouse import NoMouse
from mouse.m700_ultra import M700Ultra
from mouse.mchose_k7_v2 import MchoseK7V2
from mouse.mchose_l7_ultra import MchoseL7Ultra


class TestMouseModels(unittest.TestCase):
    def test_models_list(self):
        """Test that models list is properly populated"""
        self.assertGreaterEqual(len(models), 2)
        self.assertEqual(models[0], NoMouse)
        self.assertEqual(models[1], M700Ultra)
        self.assertIn(MchoseK7V2, models)
        self.assertIn(MchoseL7Ultra, models)
        self.assertEqual(models[:4], [NoMouse, M700Ultra, IPIFloat, MchoseK7V2])

        # Check that all models inherit from MouseAbstract
        for model in models:
            self.assertTrue(issubclass(model, MouseAbstract))

    def test_no_mouse(self):
        """Test NoMouse model behavior"""
        no_mouse = NoMouse()
        self.assertEqual(no_mouse.get_battery(), -1)
        self.assertEqual("No Mouse", str(no_mouse))

    @patch("hid.enumerate")
    @patch("hid.device")
    def test_m700_ultra_success(self, mock_device, mock_enumerate):
        """Test M700Ultra with successful HID communication"""
        # Mock HID device enumeration to return our target mouse
        mock_enumerate.return_value = [
            {
                "vendor_id": 12815,
                "product_id": 8842,
                "usage_page": 65308,
                "path": b"test_path",
            }
        ]

        # Mock HID device operations
        mock_hid_device = MagicMock()
        mock_device.return_value = mock_hid_device
        # Mock read to return a response with battery level 85 at index 8
        mock_response = [0, 0, 0, 0, 0, 0, 0, 0, 85, 0, 0, 0, 0, 0, 0, 0]
        mock_hid_device.read.return_value = mock_response

        # Test model
        mouse = M700Ultra()
        battery = mouse.get_battery()

        # Check results
        self.assertEqual(battery, 85)
        mock_hid_device.open_path.assert_called_with(b"test_path")
        mock_hid_device.write.assert_called_once()
        mock_hid_device.read.assert_called_once()

    @patch("hid.enumerate")
    def test_m700_ultra_no_device_found(self, mock_enumerate):
        """Test M700Ultra when no device is found"""
        # Mock empty device enumeration
        mock_enumerate.return_value = []

        # Test model
        mouse = M700Ultra()

        # Should raise an exception when no device is found
        with self.assertRaises(Exception) as context:
            mouse.get_battery()

        self.assertEqual(str(context.exception), "Mouse not found")

    @patch("hid.enumerate")
    @patch("hid.device")
    def test_m700_ultra_read_error(self, mock_device, mock_enumerate):
        """Test M700Ultra with HID read error"""
        # Mock HID device enumeration
        mock_enumerate.return_value = [
            {
                "vendor_id": 12815,
                "product_id": 8842,
                "usage_page": 65308,
                "path": b"test_path",
            }
        ]

        # Mock HID device operations
        mock_hid_device = MagicMock()
        mock_device.return_value = mock_hid_device
        # Mock read to raise an exception
        mock_hid_device.read.side_effect = Exception("HID read error")

        # Test model
        mouse = M700Ultra()

        # Should propagate the exception
        with self.assertRaises(Exception):
            battery = mouse.get_battery()

    @patch("hid.enumerate")
    @patch("hid.device")
    def test_mchose_k7_v2_success(self, mock_device, mock_enumerate):
        """Test MchoseK7V2 with successful HID communication"""
        mock_enumerate.return_value = [
            {
                "vendor_id": 0x3837,
                "product_id": 0x1014,
                "usage_page": 0xFF01,
                "interface_number": 2,
                "path": b"test_path",
            }
        ]

        mock_hid_device = MagicMock()
        mock_device.return_value = mock_hid_device
        mock_response = [
            0x4D,
            0x01,
            0x01,
            0x10,
            0x00,
            0x09,
            0x00,
            0x00,
            0x37,
            0x38,
            0x26,
            0x40,
            0x04,
            0x00,
            0x00,
            0x00,
            0x00,
            0x10,
            0x02,
            0x00,
            0x5E,
            0x00,
        ] + [0x00] * 42
        mock_hid_device.read.return_value = mock_response

        mouse = MchoseK7V2()
        battery = mouse.get_battery()

        self.assertEqual(battery, 94)
        mock_hid_device.open_path.assert_called_with(b"test_path")
        mock_hid_device.write.assert_called_once_with(mouse._build_device_info_request())
        mock_hid_device.read.assert_called_once_with(64, timeout_ms=2000)
        mock_hid_device.close.assert_called_once()

    @patch("hid.enumerate")
    def test_mchose_k7_v2_no_device_found(self, mock_enumerate):
        """Test MchoseK7V2 when no device is found"""
        mock_enumerate.return_value = []

        mouse = MchoseK7V2()

        with self.assertRaises(Exception) as context:
            mouse.get_battery()

        self.assertEqual(str(context.exception), "Mouse not found")


if __name__ == "__main__":
    unittest.main()
