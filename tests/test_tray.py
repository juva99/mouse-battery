import unittest
from unittest.mock import MagicMock, patch
import sys
import os
from pathlib import Path

# Add parent directory to path in a more robust way
sys.path.insert(0, str(Path(__file__).parent.parent))

from tray import BatteryTray
from mouse.mouse import MouseAbstract


class MockMouse(MouseAbstract):
    """Mock mouse for testing"""

    def __init__(self, battery_level=100):
        self.battery_level = battery_level

    def get_battery(self) -> float | int:
        return self.battery_level

    def __str__(self):
        return "Mock Mouse"


class TestBatteryTray(unittest.TestCase):
    def setUp(self):
        # Create mocks
        self.mock_models = [
            lambda: MockMouse(100),
            lambda: MockMouse(50),
            lambda: MockMouse(-1),
        ]
        self.load_mouse_patcher = patch("tray.load_last_selected_mouse", return_value=0)
        self.save_mouse_patcher = patch("tray.save_last_selected_mouse")
        self.mock_load_last_selected_mouse = self.load_mouse_patcher.start()
        self.mock_save_last_selected_mouse = self.save_mouse_patcher.start()
        self.addCleanup(self.load_mouse_patcher.stop)
        self.addCleanup(self.save_mouse_patcher.stop)

        # Mock pystray.Icon to avoid GUI interactions
        self.mock_icon = MagicMock()
        with patch("pystray.Icon", return_value=self.mock_icon):
            with patch("PIL.Image.open"):  # Mock image loading
                self.tray = BatteryTray(self.mock_models, update_interval=1)

    def test_initialization(self):
        """Test that the tray initializes correctly"""
        self.assertEqual(len(self.tray.models), 3)
        self.assertEqual(self.tray.current_model_index, 0)
        self.assertEqual(self.tray.update_interval, 1)

    def test_set_model(self):
        """Test that changing the model works correctly"""
        # Mock needed methods
        self.tray.icon = MagicMock()
        self.tray.update_icon = MagicMock()

        # Set model to index 1
        self.tray.set_model(1)

        # Check if correctly updated
        self.assertEqual(self.tray.current_model_index, 1)
        self.tray.icon.update_menu.assert_called_once()
        self.tray.update_icon.assert_called_once()

    def test_update_icon(self):
        """Test icon update with different battery levels"""
        # Mock needed objects
        self.tray.icon = MagicMock()

        # Normal battery
        self.tray.current_model_index = 0  # 100% battery
        self.tray.update_icon()
        self.tray.icon.icon = self.tray.create_icon(100)
        self.assertEqual(self.tray.icon.title, "Battery: 100%")

        # Low battery
        self.tray.current_model_index = 1  # 50% battery
        self.tray.update_icon()
        self.tray.icon.icon = self.tray.create_icon(50)
        self.assertEqual(self.tray.icon.title, "Battery: 50%")

        # Error battery
        self.tray.current_model_index = 2  # Error (-1)
        self.tray.update_icon()
        self.assertEqual(self.tray.icon.title, "No mouse found!")

    @patch("PIL.Image.new")
    @patch("PIL.ImageDraw.Draw")
    def test_create_icon(self, mock_draw, mock_image_new):
        """Test icon creation with different battery levels"""
        # Mock image setup
        mock_image = MagicMock()
        mock_image_new.return_value = mock_image
        mock_draw_obj = MagicMock()
        mock_draw.return_value = mock_draw_obj

        with patch("PIL.Image.open") as mock_open:
            # Test error icon
            self.tray.create_icon(-1)
            mock_open.assert_called_once()

        # Test different colors
        self.tray.create_icon(100)  # Green
        mock_image_new.assert_called_with("RGBA", (64, 64), (0, 0, 0, 0))
        self.assertIn("green", self._rectangle_fill_colors(mock_draw_obj))

        mock_draw_obj.rectangle.reset_mock()
        self.tray.create_icon(30)  # Yellow
        self.assertIn("yellow", self._rectangle_fill_colors(mock_draw_obj))

        mock_draw_obj.rectangle.reset_mock()
        self.tray.create_icon(10)  # Red
        self.assertIn("red", self._rectangle_fill_colors(mock_draw_obj))

    def test_icon_empty_area_is_transparent(self):
        levels = [
            (0, None),
            (10, (255, 0, 0, 255)),
            (19, (255, 0, 0, 255)),
            (20, (255, 255, 0, 255)),
            (49, (255, 255, 0, 255)),
            (50, (0, 128, 0, 255)),
            (99, (0, 128, 0, 255)),
            (100, (0, 128, 0, 255)),
        ]
        for level, color in levels:
            with self.subTest(level=level):
                icon = self.tray.create_icon(level)
                self.assertEqual(icon.mode, "RGBA")
                self.assertEqual(icon.getpixel((0, 0)), (0, 0, 0, 0))
                self.assertEqual(icon.getpixel((4, 32)), (255, 255, 255, 255))
                self.assertEqual(icon.getpixel((62, 32)), (255, 255, 255, 255))
                fill_end = int(9 + 46 * level / 100)
                for y in (17, 32, 47):
                    for x in range(9, 56):
                        expected = (
                            color if level > 0 and x <= fill_end else (0, 0, 0, 0)
                        )
                        self.assertEqual(icon.getpixel((x, y)), expected)

    def _rectangle_fill_colors(self, draw_obj):
        return [
            call.kwargs["fill"]
            for call in draw_obj.rectangle.call_args_list
            if "fill" in call.kwargs
        ]


if __name__ == "__main__":
    unittest.main()
