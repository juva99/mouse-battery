import hid
from mouse.mouse import MouseAbstract
from time import sleep

REQUEST_DATA = b"\x04 \x00\x1a\x06\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00"


class M700Ultra(MouseAbstract):
    def __init__(self):
        self.vid = 12815
        self.pid = 8842
        self.usage_page = 65308
        self.response_size = 16

    def get_battery(self) -> float | int:
        """
        Get the battery percentage of the mouse

        Returns:
            float: Battery percentage between 0 and 100
        """
        path = self._extract_path()
        if not path:
            raise Exception("Mouse not found")

        # init device
        self.dev = hid.device()
        self.dev.open_path(path)

        # write request
        self.dev.write(REQUEST_DATA)

        # read response
        sleep(0.2)
        response = self.dev.read(self.response_size)
        return response[8]

    def __str__(self):
        """
        String representation of the mouse

        Returns:
            str: Description of the mouse with battery percentage
        """
        return "M700 Ultra"

    def _extract_path(self) -> str:
        for device in hid.enumerate():
            if (
                device["vendor_id"] == self.vid
                and device["product_id"] == self.pid
                and device["usage_page"] == self.usage_page
            ):
                return device["path"]
        return ""
