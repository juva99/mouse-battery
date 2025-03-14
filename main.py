from tray import BatteryTray
from mouse import models

if __name__ == "__main__":
    # Create and start the battery tray application with default settings
    tray = BatteryTray(models)
    tray.run()
