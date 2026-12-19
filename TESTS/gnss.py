from serial import Serial
from pynmeagps import NMEAReader, ERR_IGNORE

print("trwgQ26xxx, 19.12.2026\nStarting GNSS read loop...")

ser = Serial("/dev/ttyACM0", 9600, timeout=1)
nmr = NMEAReader(ser, quitonerror=ERR_IGNORE)

state = {
	"time": None,
	"date": None,
	"lat": None,
	"lon": None,
	"fix": "NO FIX",
	"used": 0,
	"visible": 0,
	"satellites": {}
}

try:
	while True:
		_, msg = nmr.read()

		if msg is None:
			continue

		if msg.msgID == "GSV":
			system = msg.talker

			state["satellites"][system] = int(msg.numSV or 0)

			state["visible"] = sum(
				state["satellites"].values()
			)

		elif msg.msgID == "RMC":
			state["time"] = msg.time
			state["date"] = msg.date

		elif msg.msgID == "GGA":
			state["used"] = int(msg.numSV or 0)

			if msg.lat not in (None, ""):
				state["lat"] = msg.lat

			if msg.lon not in (None, ""):
				state["lon"] = msg.lon

		elif msg.msgID == "GSA":
			nav = int(msg.navMode or 1)

			if nav == 1:
				state["fix"] = "NO FIX"
			elif nav == 2:
				state["fix"] = "2D FIX"
			elif nav == 3:
				state["fix"] = "3D FIX"

		lat = f"{state['lat']:.1f}" if state["lat"] is not None else "None"
		lon = f"{state['lon']:.1f}" if state["lon"] is not None else "None"

		print(
			f"\rUTC:{state['date']} {state['time']} | "
			f"FIX:{state['fix']:8} | "
			f"USED:{state['used']:2} | "
			f"VIS:{state['visible']:2} | "
			f"LAT:{lat} | "
			f"LON:{lon}",
			end="",
			flush=True
		)

except KeyboardInterrupt:
	print("\nFinished.")

finally:
	ser.close()
