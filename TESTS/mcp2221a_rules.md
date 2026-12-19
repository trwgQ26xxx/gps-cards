# MCP2221A – udev rule (access without root) for Debian

Allows reading the MCP2221A chip (USB `04d8:00dd`) over HID without `sudo`.

## 1. Create the rule file

```bash
sudo nano /etc/udev/rules.d/99-mcp2221a.rules
```

## 2. Paste the content

```udev
ACTION=="add|change", SUBSYSTEM=="usb", ENV{DEVTYPE}=="usb_device", ATTR{idVendor}=="04d8", ATTR{idProduct}=="00dd", MODE="0666"
```

## 3. Reload the rules

```bash
sudo udevadm control --reload-rules
sudo udevadm trigger
```

## 4. Verify

Unplug and reconnect the device, or restart PC. Then run:

```bash
python read_tmp1075.py
```

> `MODE="0666"` gives every user on the system access to the device.
