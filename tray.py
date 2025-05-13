import pystray
import threading
from PIL import Image, ImageDraw, ImageFont
from pathlib import Path as pt
from mouse import MouseAbstract

# Import startup functions from utils.py
from utils import (
    is_startup_enabled,
    set_startup,
    load_last_selected_mouse,
    save_last_selected_mouse,
)


class BatteryTray:
    def __init__(self, models, update_interval=60):
        """
        Initialize the battery tray application.

        Args:
            models: List of mouse model classes to be instantiated
            update_interval: Time in seconds between battery status updates
        """
        self.stopped = threading.Event()
        self.models: list[MouseAbstract] = [model() for model in models]

        # Load last selected mouse model index
        loaded_index = load_last_selected_mouse(default_index=0)
        if 0 <= loaded_index < len(self.models):
            self.current_model_index = loaded_index
        else:
            self.current_model_index = (
                0  # Default to the first model if loaded index is invalid
            )

        self.startup_menu_item = pystray.MenuItem(
            "Run on Startup",
            self.toggle_startup_action,
            checked=lambda item: is_startup_enabled(),
        )

        menu = self.create_menu()
        self.icon = pystray.Icon("BatteryTray", icon=self.create_icon(0), menu=menu)
        self.update_interval: int = update_interval
        self.image_dir: pt = pt(__file__).parent / "images"

    def create_menu(self) -> pystray.Menu:
        """
        Create the system tray menu.

        Returns:
            A configured pystray Menu object
        """
        model_submenu_items = self.create_model_menu()
        model_submenu = pystray.Menu(*model_submenu_items)

        return pystray.Menu(
            self.startup_menu_item,
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("Model", model_submenu),
            pystray.MenuItem("Exit", self.exit_app),
        )

    def toggle_startup_action(self, icon, item):
        """Callback to toggle the startup state."""
        current_state = is_startup_enabled()
        set_startup(not current_state)

    def exit_app(self) -> None:
        """
        Stop the application and clean up resources.
        """
        self.stopped.set()
        self.icon.stop()

    def create_model_menu(self) -> list:
        """
        Create the submenu for selecting mouse models.

        Returns:
            A list of pystray MenuItems representing available mouse models
        """
        items = []

        def create_action_function(index):
            def action_function():
                self.set_model(index)

            return action_function

        def create_check_function(index):
            def check_function(item):
                return self.current_model_index == index

            return check_function

        for idx, model in enumerate(self.models):
            items.append(
                pystray.MenuItem(
                    str(model),
                    create_action_function(idx),
                    checked=create_check_function(idx),
                )
            )

        return items

    def set_model(self, idx: int) -> None:
        """
        Set the current mouse model and update the interface.

        Args:
            idx: The index of the selected model
        """
        if 0 <= idx < len(self.models):
            self.current_model_index = idx
            save_last_selected_mouse(
                self.current_model_index
            )  # Save the newly selected index
            self.icon.update_menu()
            self.update_icon()
        else:
            print(f"Attempted to set invalid model index: {idx}")

    def create_icon(self, number: float | int) -> Image.Image:
        """
        Create an icon showing the battery percentage, with color coding.

        Args:
            number: The battery percentage to display

        Returns:
            Image: The generated icon image

        Notes:
            - Red color used for battery < 20%
            - Yellow color used for battery < 50%
            - Green color used for battery >= 50%
            - Returns error icon for negative values
        """
        if number < 0:
            return Image.open(self.image_dir / "error.png")
        width, height = 64, 64
        color = "green"
        if number < 20:
            color = "red"
        elif number < 50:
            color = "yellow"

        image = Image.new("RGBA", (width, height), color)
        draw = ImageDraw.Draw(image)

        try:
            font = ImageFont.truetype("arial.ttf", 45)
        except IOError:
            font = ImageFont.load_default()

        text = str(number)
        text_width, text_height = draw.textbbox((0, 0), text, font=font)[2:]
        text_x = (width - text_width) // 2
        text_y = (height - text_height) // 2

        draw.text((text_x, text_y), text, fill="black", font=font)
        return image

    def update_loop(self, icon) -> None:
        """
        Main update loop that refreshes the battery status at regular intervals.

        Args:
            icon: The pystray Icon instance
        """
        self.icon.visible = True
        while not self.stopped.is_set():
            try:
                self.update_icon()
            except Exception as e:
                print(f"Error updating icon: {e}")
                self.icon.icon = self.create_icon(-1)
            self.stopped.wait(timeout=self.update_interval)

    def update_icon(self) -> None:
        """
        Update the icon and tooltip with current battery information.
        """
        battery = self.models[self.current_model_index].get_battery()
        self.icon.icon = self.create_icon(battery)

        title = f"Battery: {battery}%"
        if battery < 0:
            if self.current_model_index == 0:
                title = "Please select model"
            else:
                title = "No mouse found!"
        self.icon.title = title

    def run(self) -> None:
        """
        Start the battery tray application.
        """
        self.icon.run(setup=self.update_loop)
