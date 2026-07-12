#!/usr/bin/env python3
"""
Test script to generate and save battery icons at different charge levels
to visually verify the new battery icon design.
"""

from tray import BatteryTray
from mouse import models
import os


def test_battery_icons():
    """Generate test battery icons at various charge levels."""

    # Create a BatteryTray instance
    tray = BatteryTray(models)

    # Test different battery levels
    test_levels = [0, 10, 25, 40, 55, 75, 90, 100]

    # Create output directory
    output_dir = "test_icons"
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)

    print("Generating test battery icons...")

    for level in test_levels:
        icon = tray.create_icon(level)
        filename = f"{output_dir}/battery_{level:03d}.png"
        icon.save(filename)
        print(f"Saved: {filename}")

    # Test error case
    error_icon = tray.create_icon(-1)
    error_filename = f"{output_dir}/battery_error.png"
    error_icon.save(error_filename)
    print(f"Saved: {error_filename}")

    print(f"\nTest icons saved to '{output_dir}' directory")
    print("You can view these files to verify the battery icon appearance.")


if __name__ == "__main__":
    test_battery_icons()
