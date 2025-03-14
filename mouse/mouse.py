from abc import ABC, abstractmethod


class MouseAbstract(ABC):
    """Abstract base class for mouse devices"""

    @abstractmethod
    def get_battery(self) -> float | int:
        """
        Get the battery percentage of the mouse

        Returns:
            float or int: Battery percentage between 0 and 100
                          Negative values indicate errors or no battery information
        """
        pass

    def __str__(self):
        """
        String representation of the mouse

        Returns:
            str: Human-readable description of the mouse model
        """
        return "Mouse Model"
