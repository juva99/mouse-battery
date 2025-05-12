import pystray
import threading
from PIL import Image, ImageDraw, ImageFont
from pathlib import Path as pt
from mouse import MouseAbstract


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
        self.current_model_index = 0  # Store index instead of string
        menu: pystray.Menu = self.create_menu()
        self.icon: pystray.Icon = pystray.Icon(
            "BatteryTray", icon=self.create_icon(0), menu=menu
        )
        self.update_interval: int = update_interval
        self.image_dir: pt = pt(__file__).parent / "images"

    def create_menu(self) -> pystray.Menu:
        """
        Create the system tray menu.

        Returns:
            A configured pystray Menu object
        """
        # Create mouse model submenu
        model_submenu = pystray.Menu(*self.create_model_menu())

        return pystray.Menu(
            pystray.MenuItem("Model", model_submenu),
            pystray.MenuItem("Exit", self.exit_app),
        )

    def exit_app(self) -> None:
        """
        Stop the application and clean up resources.
        """
        # Just stop the icon, which will automatically clean up resources
        # and exit the run loop. No need to set the stopped flag first.
        self.stopped.set()
        self.icon.stop()

    def create_model_menu(self) -> list:
        """
        Create the submenu for selecting mouse models.

        Returns:
            A list of pystray MenuItems representing available mouse models
        """
        items = []

        # Define generator functions outside the loop to avoid closure issues
        def create_action_function(index):
            # Using a function that returns a function to create proper closure
            def action_function():
                self.set_model(index)

            return action_function

        def create_check_function(index):
            # Using a function that returns a function to create proper closure
            def check_function(item):
                return self.current_model_index == index

            return check_function

        # Create menu items with properly closed functions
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
        self.current_model_index = idx
        self.icon.update_menu()
        self.update_icon()

    def create_icon(self, number: float | int) -> Image:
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
        width, height = 64, 64  # Icon size
        color = "green"
        if number < 20:
            color = "red"
        elif number < 50:
            color = "yellow"

        image = Image.new("RGBA", (width, height), color)
        draw = ImageDraw.Draw(image)

        # Load a font (system default or custom TTF)
        try:
            font = ImageFont.truetype("arial.ttf", 45)
        except IOError:
            font = ImageFont.load_default()

        # Get text size and position it in the center
        text = str(number)
        text_width, text_height = draw.textbbox((0, 0), text, font=font)[2:]
        text_x = (width - text_width) // 2
        text_y = (height - text_height) // 2

        draw.text((text_x, text_y), text, fill="black", font=font)
        return image

    def update_loop(self, icon: pystray.Icon) -> None:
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
            self.stopped.wait(timeout=self.update_interval)  # Sleep for 10 seconds

    def update_icon(self) -> None:
        """
        Update the icon and tooltip with current battery information.
        """
        # Get battery from current model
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
