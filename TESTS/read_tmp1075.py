import time
import hid

MCP2221A_USB_VID	= 0x04D8
MCP2221A_USB_PID	= 0x00DD

MCP2221A_BASE_CLOCK_HZ	= 12_000_000
MCP2221A_I2C_CLOCK_HZ	= 100_000

TMP1075_I2C_ADDRESS = 0x48
TMP1075_TIMEOUT_SECONDS = 2

POLL_INTERVAL_SECONDS = 1


def send(device, command):
	report = [0x00, *command]
	report.extend([0x00] * (65 - len(report)))
	device.write(report)
	response = device.read(65)
	if len(response) < 21:
		raise RuntimeError("MCP2221 returned an incomplete USB response.")
	return response


def set_i2c_speed(device):
	divider = MCP2221A_BASE_CLOCK_HZ // MCP2221A_I2C_CLOCK_HZ - 2
	response = send(device, [0x10, 0x00, 0x00, 0x20, divider])
	if response[0] != 0x10 or response[1] != 0x00 or response[3] != 0x20:
		raise RuntimeError("Failed to set the I2C bus speed.")


def wait_for_transfer(device, expected_bytes):
	deadline = time.monotonic() + TMP1075_TIMEOUT_SECONDS
	while time.monotonic() < deadline:
		status = send(device, [0x10])
		transferred = status[11] | (status[12] << 8)
		if transferred >= expected_bytes:
			return
		if status[8] != 0:
			if status[20] & 0x40:
				raise RuntimeError("The sensor did not acknowledge on the I2C bus (NACK).")
			raise RuntimeError("I2C transfer error or timeout.")
		time.sleep(0.01)
	raise TimeoutError("I2C transfer timed out.")


def read_i2c_data(device, length):
	deadline = time.monotonic() + TMP1075_TIMEOUT_SECONDS
	data = bytearray()
	while time.monotonic() < deadline:
		response = send(device, [0x40])
		if response[0] != 0x40 or response[1] == 0x41 or response[3] == 127:
			raise RuntimeError("Failed to receive data from the I2C bus.")
		count = response[3]
		data.extend(response[4 : 4 + count])
		if len(data) >= length:
			return bytes(data[:length])
		time.sleep(0.01)
	raise TimeoutError("Timed out while receiving I2C data.")


def read_temperature(device):
	response = send(device, [0x90, 1, 0, TMP1075_I2C_ADDRESS << 1, 0x00])
	if response[0] != 0x90 or response[1] != 0:
		raise RuntimeError("Failed to select the temperature register.")
	wait_for_transfer(device, 1)

	response = send(device, [0x91, 2, 0, (TMP1075_I2C_ADDRESS << 1) | 1])
	if response[0] != 0x91 or response[1] != 0:
		raise RuntimeError("Failed to start the temperature read.")
	wait_for_transfer(device, 2)

	msb, lsb = read_i2c_data(device, 2)
	value = (((msb << 8) | lsb) >> 4) & 0x0FFF
	if value & 0x800:
		value -= 0x1000
	return value * 0.0625


print("trwgQ26xxx, 19.12.2026\nStarting temperature read loop...")
devices = hid.enumerate(MCP2221A_USB_VID, MCP2221A_USB_PID)
if not devices:
	raise SystemExit("MCP2221A not found (USB VID:PID 04D8:00DD).")

device = hid.device()
device.open_path(devices[0]["path"])

try:
	set_i2c_speed(device)

	while True:
		print(f"\rTemperature: {read_temperature(device):5.1f}*C", end="", flush=True)
		time.sleep(POLL_INTERVAL_SECONDS)

except KeyboardInterrupt:
	print("\nFinished.")

finally:
	device.close()
