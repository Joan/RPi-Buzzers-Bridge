import os
os.environ['GPIOZERO_PIN_FACTORY'] = 'rpigpio'

import asyncio           # type: ignore
import evdev             # type: ignore
import socketio          # type: ignore
from gpiozero import LED # type: ignore

led = LED(17)

def load_config():
	config = {}
	for path in ['/boot/firmware/_PI-BUZZERS.conf', '/tmp/buzzer-env']:
		try:
			with open(path) as f:
				for line in f:
					line = line.strip()
					if line and not line.startswith('#'):
						key, value = line.split('=', 1)
						config[key.strip()] = value.strip()
		except FileNotFoundError:
			pass
	return config
config = load_config()

def find_devices():
	xbox_buzzers = {
		'green': None,
		'red': None,
		'blue': None,
		'yellow': None,
	}
	ps3_buzzers = []
	
	for path in sorted(evdev.list_devices()):
		
		device = evdev.InputDevice(path)
		name = device.name.lower()
		
		if 'wbuzz' in name:
			ps3_buzzers.append(path)
		else:
			for buzzer in xbox_buzzers:
				if "Microsoft X-Box 360 Big Button" in device.name and buzzer in device.name:
					xbox_buzzers[buzzer] = path
					break
	
	return xbox_buzzers, ps3_buzzers

def set_led(state):
	# state: 0 = off, 1 = on, -1 = default (mmc0)
	trigger = 'mmc0' if state == -1 else 'none'
	with open('/sys/class/leds/ACT/trigger', 'w') as f:
		f.write(trigger)
	if state != -1:
		with open('/sys/class/leds/ACT/brightness', 'w') as f:
			f.write(str(max(0, state)))

sio = socketio.AsyncClient()

# Xbox Big Buttons

XBOX_BUTTONS = {
	304: 'a',     # A (SOUTH)
	305: 'b',     # B (EAST)
	307: 'x',     # X (NORTH)
	308: 'y',     # Y (WEST)
	315: 'start', # Start
	316: 'xbox',  # XBox (MODE)
	318: 'buzz',  # Buzzer (THUMBR)
	278: 'back',  # Back
}

XBOX_AXES = {
	(0, -1): 'left',
	(0,  1): 'right',
	(1, -1): 'up',
	(1,  1): 'down',
}

async def watch_xbox(path, buzzer):
	
	device = evdev.InputDevice(path)
	print(f"Listening to Xbox BB {buzzer.capitalize()} on {path}")
	
	async for event in device.async_read_loop():
		if event.type == evdev.ecodes.EV_KEY and event.value == 1:
			button = XBOX_BUTTONS.get(event.code)
		elif event.type == evdev.ecodes.EV_ABS:
			button = XBOX_AXES.get((event.code, event.value))
		else:
			button = None
		
		if button is not None:
			buzzer_name = f"xbox_bb_{buzzer}"
			led.blink(on_time=0.15, off_time=0, n=1, background=True)
			print(f"Xbox BB {buzzer.capitalize()} ({buzzer_name}) pressed on {button}")
			if sio.connected:
				await sio.emit(config['SIO_PRESS_COMMAND'], {'buzzer': buzzer_name, 'button': button})

# PS3 Quiz

PS3_BUTTONS = {
	0: 'buzz',
	1: 'yellow',
	2: 'green',
	3: 'orange',
	4: 'blue',
}

async def watch_ps3(path, receiver_index):
	
	device = evdev.InputDevice(path)
	print(f"Listening to PS3 buzzers (receiver #{receiver_index}) on {path}")
	
	async for event in device.async_read_loop():
		if event.type == evdev.ecodes.EV_KEY and event.value == 1:
			index = event.code - 704
			buzzer = index // 5
			buzzer_num = (buzzer + 1) + receiver_index * 4
			buzzer_name = f"ps3_wbuzz_{buzzer_num}"
			button_index = index % 5
			button = PS3_BUTTONS.get(button_index)
			if buzzer is not None and button is not None:
				led.blink(on_time=0.15, off_time=0, n=1, background=True)
				print(f"PS3 Wbuzz #{buzzer_num} ({buzzer_name}) pressed on {button}")
				if sio.connected:
					await sio.emit(config['SIO_PRESS_COMMAND'], {'buzzer': buzzer_name, 'button': button})

async def connect_to_server(xbox_found, ps3_found):
	
	print(f"Attempting connection to the server at {config['SERVER_URL']}…")
	attempt = 1
	while True:
		try:
			await sio.connect(config['SERVER_URL'])
			await sio.emit(config['SIO_CONNECT_COMMAND'], {'xbox_bb': xbox_found, 'ps3_wbuzz': ps3_found})
			print("Connected and ready!")
			print(f"!!! Remember to press the red button for 2 sec before unplugging the RPi !!!")
			set_led(1)
			break
		except Exception:
			if attempt == 1:
				print("Connection failed, retrying every 5 sec…")
			attempt += 1
			await asyncio.sleep(5)

async def main():
	
	print("Looking for buzzers…")
	attempt = 1
	while True:
		xbox_buzzers, ps3_buzzers = find_devices()
		xbox_found = not None in xbox_buzzers.values()
		ps3_found = len(ps3_buzzers) > 0
		
		if not xbox_found and not ps3_found:
			if attempt == 1:
				print(f"No buzzers found, retrying every 5 sec…")
			attempt += 1
			await asyncio.sleep(5)
		else:
			if xbox_found:
				print("Xbox BB buzzers found")
			if ps3_found:
				count = len(ps3_buzzers)
				print(f"PS3 buzzers found ({count} receiver{'s' if count > 1 else ''})")
			break
	
	tasks = [connect_to_server(xbox_found, ps3_found)]
	if xbox_found:
		tasks += [watch_xbox(path, buzzer) for buzzer, path in xbox_buzzers.items() if path]
	if ps3_found:
		tasks += [watch_ps3(path, i) for i, path in enumerate(ps3_buzzers)]
	await asyncio.gather(*tasks)

asyncio.run(main())
