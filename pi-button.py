from gpiozero import Button
from signal import pause
import subprocess

btn = Button(3, pull_up=True, hold_time=2)
long_press = False

def on_pressed():
	global long_press
	long_press = False

def on_released():
	if not long_press:
		print("Pi button short press: restarting network and buzzers setup...")
		subprocess.run(['systemctl', 'restart', 'network-setup.service'])
		subprocess.run(['systemctl', 'restart', 'buzzers.service'])

def on_held():
	global long_press
	long_press = True
	print("Pi button long press: stopping buzzers service and shutting down...")
	subprocess.run(['systemctl', 'stop', 'buzzers.service'])
	subprocess.run(['poweroff'])

btn.when_pressed = on_pressed
btn.when_released = on_released
btn.when_held = on_held

print("Listening for button presses...")
pause()
