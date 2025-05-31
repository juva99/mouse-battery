import hid
from mouse.mouse import MouseAbstract
from time import sleep


class IPIFloat(MouseAbstract):
    def __init__(self):
        self.vid = 0x372E
        self.pid = 0x1014
        self.usage_page = 0xFF00  # Match descriptor
        self.interface_number = 2
        self.report_id = 0x03
        self.response_size = 64

    def get_battery(self) -> float | int:
        path = self._extract_path()
        if not path:
            raise Exception("Mouse not found")

        dev = hid.device()
        dev.open_path(path)

        feature_report = [0x03, 0x98, 0x50, 0x00, 0x01, 0x47] + [0x00] * (self.response_size - 6)
        dev.send_feature_report(bytes(feature_report))
        sleep(0.2)

        response = dev.get_feature_report(self.report_id, self.response_size)
        return response[1]


    def __str__(self):
        return "IPI Float"

    def _extract_path(self) -> str:
        for device in hid.enumerate():
            if (
                device["vendor_id"] == self.vid and
                device["product_id"] == self.pid and
                device.get("interface_number") == self.interface_number and
                device.get("usage_page") == self.usage_page
            ):
                return device["path"]
        return ""
