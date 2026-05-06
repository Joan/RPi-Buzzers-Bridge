import asyncio
import evdev
import subprocess

BUTTONS = {
	304: 'A (SOUTH)',
	305: 'B (EAST)',
	307: 'X (NORTH)',
	308: 'Y (WEST)',
	315: 'Start',
	316: 'XBox (MODE)',
	318: 'Buzzer (THUMBR)',
	278: 'Back',
}

AXES = {
	(0, -1): '←',
	(0,  1): '→',
	(1, -1): '↑',
	(1,  1): '↓',
}

def find_buzzers():
	COLORS = {
		'green': None,
		'red': None,
		'blue': None,
		'yellow': None,
	}
	
	for path in evdev.list_devices():
		
		device = evdev.InputDevice(path)
		
		for color in COLORS:
			if "Microsoft X-Box 360 Big Button" in device.name and color in device.name:
				COLORS[color] = path
				break
	
	return COLORS

def set_led(state):
	# state: 0 = off, 1 = on, -1 = default (mmc0)
	trigger = 'mmc0' if state == -1 else 'none'
	with open('/sys/class/leds/ACT/trigger', 'w') as f:
		f.write(trigger)
	if state != -1:
		with open('/sys/class/leds/ACT/brightness', 'w') as f:
			f.write(str(max(0, state)))

async def watch(path, color):
	
	device = evdev.InputDevice(path)
	print(f"Listening to {color} on {path}")
	
	async for event in device.async_read_loop():
		
		if event.type == evdev.ecodes.EV_KEY and event.value == 1:
			label = BUTTONS.get(event.code)
		elif event.type == evdev.ecodes.EV_ABS:
			label = AXES.get((event.code, event.value))
		else:
			label = None
		
		if label:
			print(f"{color.capitalize()} : {label}")

async def main():
	buzzers = find_buzzers()
	missing = [color for color, path in buzzers.items() if path is None]
	if missing:
		print(f"Buzzers not found: {missing}")
		return
	else:
		print("All buzzers found")
		set_led(1)
	
	await asyncio.gather(*[watch(path, color) for color, path in buzzers.items()])

asyncio.run(main())
