# filepath: d:\\Code\\mouse-battery\\utils.py
import sys
import os
import winreg
import appdirs  # Added appdirs import

APP_NAME = "MouseBatteryTrayApp"
APP_AUTHOR = "juva"
REG_PATH = r"Software\\Microsoft\\Windows\\CurrentVersion\\Run"

# --- Additions for saving/loading last selected mouse ---
LAST_MOUSE_CONFIG_FILE = "last_mouse.txt"  # Simple text file to store the index


def get_config_path() -> str:
    """Gets the path for the configuration file using appdirs."""
    # Use appdirs to get the user-specific data directory
    data_dir = appdirs.user_data_dir(appname=APP_NAME, appauthor=APP_AUTHOR)

    # Create the directory if it doesn't exist
    if not os.path.exists(data_dir):
        os.makedirs(data_dir, exist_ok=True)
        print(f"Created application data directory: {data_dir}")

    return os.path.join(data_dir, LAST_MOUSE_CONFIG_FILE)


def save_last_selected_mouse(index: int):
    """Saves the index of the last selected mouse model."""
    config_path = get_config_path()
    try:
        with open(config_path, "w") as f:
            f.write(str(index))
        print(f"Saved last selected mouse index ({index}) to {config_path}")
    except IOError as e:
        print(f"Error saving last selected mouse index to {config_path}: {e}")


def load_last_selected_mouse(default_index: int = 0) -> int:
    """Loads the index of the last selected mouse model."""
    config_path = get_config_path()
    try:
        if os.path.exists(config_path):
            with open(config_path, "r") as f:
                content = f.read().strip()
                if content.isdigit():
                    print(
                        f"Loaded last selected mouse index ({int(content)}) from {config_path}"
                    )
                    return int(content)
                else:
                    print(f"Invalid content in {config_path}. Using default index.")
        else:
            print(f"Config file {config_path} not found. Using default index.")
    except IOError as e:
        print(f"Error loading last selected mouse index from {config_path}: {e}")
    except ValueError:
        print(f"Corrupted data in {config_path}. Using default index.")
    return default_index


# --- End of additions ---


def get_executable_path():
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        # Running as a bundled executable (e.g., PyInstaller)
        return sys.executable
    else:
        # Running as a script (primarily for development)
        # This constructs a command to run the script with pythonw.exe to avoid console
        python_exe = sys.executable.replace("python.exe", "pythonw.exe")
        # Basic fallback if pythonw.exe is not in the same dir (e.g. venv)
        if (
            not os.path.exists(python_exe)
            and "pythonw.exe" not in sys.executable.lower()
        ):
            # Try to find pythonw.exe in the same directory as python.exe
            python_dir = os.path.dirname(sys.executable)
            pythonw_candidate = os.path.join(python_dir, "pythonw.exe")
            if os.path.exists(pythonw_candidate):
                python_exe = pythonw_candidate
            else:  # Fallback to python.exe if pythonw.exe cannot be reliably found
                python_exe = sys.executable
        script_path = os.path.abspath(sys.argv[0])
        return f'\\"{python_exe}\\" \\"{script_path}\\"'


def is_startup_enabled():
    try:
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, REG_PATH, 0, winreg.KEY_READ)
        winreg.QueryValueEx(key, APP_NAME)  # Check if value exists
        winreg.CloseKey(key)
        return True
    except FileNotFoundError:
        return False  # Key or value not found
    except Exception as e:
        print(f"Error checking startup status for '{APP_NAME}': {e}")
        return False


def set_startup(enable: bool):
    executable_path = get_executable_path()
    try:
        # Using CreateKey to ensure the Run key exists (it usually does)
        key = winreg.CreateKey(winreg.HKEY_CURRENT_USER, REG_PATH)
        if enable:
            winreg.SetValueEx(key, APP_NAME, 0, winreg.REG_SZ, executable_path)
            print(f"Application '{APP_NAME}' set to run on startup: {executable_path}")
        else:
            try:
                winreg.DeleteValue(key, APP_NAME)
                print(f"Application '{APP_NAME}' removed from startup.")
            except FileNotFoundError:
                print(
                    f"Application '{APP_NAME}' was not in startup (already disabled)."
                )
        winreg.CloseKey(key)
    except PermissionError:
        print(f"Permission denied. Could not modify startup settings for '{APP_NAME}'.")
    except Exception as e:
        print(f"Error setting startup status for '{APP_NAME}': {e}")
