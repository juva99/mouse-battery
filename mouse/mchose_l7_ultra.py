from time import sleep

import hid

from mouse.mouse import MouseAbstract


class MchoseL7Ultra(MouseAbstract):
    def __init__(self):
        self.vendor_ids = (0x5253, 0x3837)
        self.product_ids = (0x00B1, 0x4016)
        self.receiver_ids = (0x1020, 0x1021)
        self.usage_page = 0xFF01
        self.report_id = 0x11
        self.command_id = 0x06
        self.report_size = 21
        self.attempts = 6
        self.response_delay = 0.1

    def get_battery(self) -> int:
        paths = self._extract_paths()
        if not paths:
            raise RuntimeError("Mouse not found")

        errors = []
        for path in paths:
            dev = hid.device()
            try:
                dev.open_path(path)
                for _ in range(self.attempts):
                    request = self._build_device_info_request()
                    if dev.send_feature_report(request) != len(request):
                        raise OSError("Incomplete battery request")
                    sleep(self.response_delay)
                    response = dev.get_feature_report(self.report_id, self.report_size)
                    battery = self._parse_battery_response(response)
                    if battery is not None:
                        return battery
            except OSError as error:
                errors.append(str(error))
            finally:
                dev.close()

        detail = "; ".join(errors) or "no matching device-info response"
        raise RuntimeError(f"Battery response not found: {detail}")

    def __str__(self):
        return "MCHOSE L7 Ultra / Ultra+"

    def _extract_paths(self) -> list[bytes]:
        candidates = [
            device
            for device in hid.enumerate()
            if device["vendor_id"] in self.vendor_ids
            and device["product_id"] in self.product_ids + self.receiver_ids
            and device.get("usage_page") == self.usage_page
        ]
        # A receiver can be idle while the same mouse is connected by cable.
        candidates.sort(key=lambda device: device["product_id"] not in self.product_ids)
        return list(dict.fromkeys(device["path"] for device in candidates))

    def _build_device_info_request(self) -> bytes:
        # The report ID stays unchanged; every payload byte is inverted.
        return bytes([self.report_id, self.command_id ^ 0xFF]) + bytes([0xFF]) * 19

    def _parse_battery_response(self, response: list[int] | bytes) -> int | None:
        data = bytes(response)
        if (
            len(data) < 13
            or data[0] != self.report_id
            or data[1] != (self.command_id ^ 0xFF)
        ):
            return None

        payload = bytes(value ^ 0xFF for value in data[2:13])
        vendor_id = int.from_bytes(payload[0:2], "little")
        product_id = int.from_bytes(payload[2:4], "little")
        if vendor_id not in self.vendor_ids or product_id not in self.product_ids:
            return None

        flags = payload[8]
        if (flags & 0x07) == 1 and not (flags & 0x08):
            return None

        battery = payload[9]
        return battery if battery <= 100 else None
