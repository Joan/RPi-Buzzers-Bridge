import asyncio
import evdev

PS3_BUZZ_BASE = 704

PS3_BUTTONS = {
	0: 'buzz',
	1: 'yellow',
	2: 'green',
	3: 'orange',
	4: 'blue',
}

def decode_ps3_buzz(code):
	index = code - PS3_BUZZ_BASE
	buzzer = index // 5
	button = index % 5
	return buzzer, PS3_BUTTONS.get(button)

def find_ps3_buzzers():
	for path in evdev.list_devices():
		device = evdev.InputDevice(path)
		if 'wbuzz' in device.name.lower():
			return path
	return None

async def watch_ps3(path):
	device = evdev.InputDevice(path)
	print(f"Listening to PS3 buzzers on {path}")
	async for event in device.async_read_loop():
		if event.type == evdev.ecodes.EV_KEY and event.value == 1:
			buzzer, button = decode_ps3_buzz(event.code)
			if buzzer is not None and button is not None:
				print(f"Buzzer #{buzzer} pressed on {button}")

async def main():
	print("Looking for PS3 buzzers…")
	while True:
		path = find_ps3_buzzers()
		if path is None:
			print("PS3 buzzers not found, retrying every 5 sec…")
			await asyncio.sleep(5)
		else:
			print(f"PS3 buzzers found on {path}")
			break

	await watch_ps3(path)

asyncio.run(main())