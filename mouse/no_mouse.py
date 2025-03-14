from mouse.mouse import MouseAbstract


class NoMouse(MouseAbstract):
    def get_battery(self) -> float | int:
        """
        Get the battery percentage of the mouse

        Returns:
            float: Battery percentage between 0 and 100
        """
        return -1

    def __str__(self):
        """
        String representation of the mouse

        Returns:
            str: Description of the mouse with battery percentage
        """
        return "No Mouse"
