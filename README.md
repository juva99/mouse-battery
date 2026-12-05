# Mouse Battery Tray Application

An elegant system tray application that shows your mouse battery percentage, making it easy to monitor when you need to recharge or replace batteries.

## Features

- Battery percentage displayed directly in the system tray
- Color-coded icon based on battery level:
  - Green: ≥ 50%
  - Yellow: 20-49%
  - Red: < 20%
- Transparent unfilled battery area to blend with the system tray background
- Support for multiple mouse models through a pluggable architecture
- Regular automatic updates
- Menu for selecting different mouse models
- Visual error indication when a mouse cannot be detected

## Requirements

- Python 3.10+
- Windows system tray support
- UV package manager (`pip install uv`)

## Installation

1. Clone the repository:

```
git clone https://github.com/yourusername/mouse-battery.git
cd mouse-battery
```

2. Set up a virtual environment and install dependencies with UV:

```
uv sync
```

## Usage

Simply run the application:

```
uv run main.py
```

The battery percentage will be shown in your system tray. Right-click to access the menu where you can:

- Select a different mouse model
- Exit the application

## MCHOSE L7 Ultra

Select **MCHOSE L7 Ultra / Ultra+** in the Model menu for either the L7 Ultra
(`0x00B1`) or L7 Ultra+ (`0x4016`). Color and battery-capacity variants use the
same integration. It recognizes vendor IDs `0x5253` and `0x3837`, direct USB
connections, and shared link IDs `0x1020` / `0x1021`. USB is preferred when
both the mouse and receiver are connected, and shared receivers are checked
for an Ultra model before accepting their battery reading.

The device IDs and battery query follow the official M HUB browser driver,
checked against an [archived M HUB bundle](https://github.com/CodeXTF2/GamingMouseWebSoftwares/blob/1c5c4ffd41dd90aad7f3885b1d3afe53709ca8be/www.mchose.com.cn/assets/index-Dn18NbJX.js).
Only device information is queried; mouse settings are not changed. Physical
L7 hardware validation is still needed. Bluetooth battery reporting is not
covered by this integration.

If no battery reading is available, wake the mouse and close M HUB or other
mouse configuration tools before trying again.

## MCHOSE G3 V2

Select **MCHOSE G3 V2** in the Model menu. The app reads the battery percentage
over USB or the 2.4 GHz receiver, preferring USB when both are connected.
The read-only query follows the [M HUB G-series web driver](https://www.mchose.com.cn/gmouse/).
The G3 V2 Pro and Bluetooth connections are not supported by this integration.

## Adding New Mouse Models

To add support for a new mouse model:

1. Create a new file in the `mouse` directory (e.g., `my_new_mouse.py`)
2. Create a class that inherits from `MouseAbstract`
3. Implement the `get_battery()` method that returns battery percentage (0-100) or a negative number on error
4. Add your class to the `models` list in `mouse/__init__.py`

In order to find the mouse communication commands you can use the following tool:

https://freeusbanalyzer.com/

To sniff the usb communication between the driver and the mouse.

Example:

```python
# mouse/my_new_mouse.py
from mouse.mouse import MouseAbstract

class MyNewMouse(MouseAbstract):
    def get_battery(self) -> float | int:
        # Logic to get battery percentage
        return 75

    def __str__(self):
        return "My New Mouse Model"
```

Then add to `mouse/__init__.py`:

```python
from mouse.my_new_mouse import MyNewMouse
# ...
models = [NoMouse, M700Ultra, MyNewMouse]
```

## Architecture

- `main.py`: Entry point that launches the application
- `tray.py`: Contains the `BatteryTray` class that handles the system tray integration
- `mouse/`: Module for mouse models:
  - `mouse.py`: Contains the abstract base class
  - `__init__.py`: Exports the available mouse models
  - Additional files for specific mouse models

## Testing

Run the tests using UV:

```
uv pip install pytest
python -m pytest
```

## Building exe

In order to build the exe file run the following command:

```
uv run pyinstaller --onefile --noconsole --add-data images:images main.py
```
