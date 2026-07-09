import hid

from mouse.mouse import MouseAbstract


class MchoseK7V2(MouseAbstract):
    def __init__(self):
        self.vid = 0x3837
        self.pid = 0x1014
        self.usage_page = 0xFF01
        self.interface_number = 2
        self.report_id = 0x4D
        self.command_id = 0x0900
        self.report_size = 64
        self.read_timeout_ms = 2000

    def get_battery(self) -> float | int:
        path = self._extract_path()
        if not path:
            raise Exception("Mouse not found")

        dev = hid.device()
        try:
            dev.open_path(path)
            dev.write(self._build_device_info_request())

            for _ in range(3):
                response = dev.read(self.report_size, timeout_ms=self.read_timeout_ms)
                if not response:
                    continue
                battery = self._parse_battery_response(response)
                if battery is not None:
                    return battery
        finally:
            dev.close()

        raise Exception("Battery response not found")

    def __str__(self):
        return "MCHOSE K7 V2"

    def _extract_path(self) -> str:
        for device in hid.enumerate():
            if (
                device["vendor_id"] == self.vid
                and device["product_id"] == self.pid
                and device.get("interface_number") == self.interface_number
                and device.get("usage_page") == self.usage_page
            ):
                return device["path"]
        return ""

    def _build_device_info_request(self) -> bytes:
        request = bytearray(self.report_size)
        request[0] = self.report_id
        request[1] = 0x01
        request[2] = 0x01
        request[3] = 0x00
        request[4] = self.command_id & 0xFF
        request[5] = (self.command_id >> 8) & 0xFF
        request[6] = 0x00
        request[7] = 0x00
        request[8] = self._checksum(request, 2, 7)
        return bytes(request)

    def _parse_battery_response(self, response: list[int] | bytes) -> int | None:
        data = bytes(response)
        payload = self._extract_payload(data)
        if payload is None or len(payload) <= 12:
            return None

        battery = payload[12]
        if 0 <= battery <= 100:
            return battery
        return None

    def _extract_payload(self, data: bytes) -> bytes | None:
        if len(data) >= 22 and data[0] == self.report_id:
            command = data[4] | (data[5] << 8)
            if command == self.command_id:
                return data[8:]

        if len(data) >= 21:
            command = data[3] | (data[4] << 8)
            if command == self.command_id:
                return data[7:]

        return None

    @staticmethod
    def _checksum(data: bytearray, start: int, end: int) -> int:
        checksum = 0
        for index in range(start, end + 1):
            checksum ^= data[index]
        return checksum
