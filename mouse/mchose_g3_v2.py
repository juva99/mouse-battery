from time import monotonic

import hid

from mouse.mouse import MouseAbstract


class MchoseG3V2(MouseAbstract):
    vendor_id = 0x3837
    wired_id = 0x418C
    receiver_id = 0x4245
    usage_page = 0xFF01
    usage = 0x10
    report_size = 64
    read_timeout_ms = 1000

    def __str__(self):
        return "MCHOSE G3 V2"

    def get_battery(self) -> int:
        paths = self._extract_paths()
        if not paths:
            raise RuntimeError("Mouse not found")

        # HIDAPI takes a leading zero for an unnumbered output report.
        request = bytes.fromhex("00 55 30 A5 0B 2E 01 01 01 00 00").ljust(
            self.report_size + 1, b"\0"
        )
        errors = []
        for path in paths:
            dev = hid.device()
            try:
                dev.open_path(path)
                if dev.write(request) != len(request):
                    raise OSError("Incomplete battery request")

                deadline = monotonic() + self.read_timeout_ms / 1000
                while (remaining_ms := int((deadline - monotonic()) * 1000)) > 0:
                    response = bytes(dev.read(self.report_size, timeout_ms=remaining_ms))
                    if not response:
                        break
                    if len(response) < 10 or response[:2] != b"\xaa\x30":
                        continue

                    # A zero battery byte indicates that no reading is available.
                    battery = response[8]
                    if 1 <= battery <= 100:
                        return battery
            except OSError as error:
                errors.append(str(error))
            finally:
                dev.close()

        detail = "; ".join(errors) or "no valid battery response"
        raise RuntimeError(f"Battery response not found: {detail}")

    def _extract_paths(self) -> list[bytes]:
        candidates = [
            device
            for device in hid.enumerate()
            if device["vendor_id"] == self.vendor_id
            and device["product_id"] in (self.wired_id, self.receiver_id)
            and device.get("usage_page") == self.usage_page
            and device.get("usage") == self.usage
        ]
        candidates.sort(key=lambda device: device["product_id"] != self.wired_id)
        return list(dict.fromkeys(device["path"] for device in candidates))
