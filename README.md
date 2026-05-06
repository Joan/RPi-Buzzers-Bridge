# RPi Buzzers Bridge

Turn a Raspberry Pi 2B into a standalone receiver / bridge for Microsoft Xbox 360 _Scene It_ buzzers (aka. Big Buttons) and Sony PlayStation 3 _Buzz!_ buzzers (aka. PS3 / Namtai Wbuzz), forwarding button presses to a Node.js server via Socket.io over Ethernet or Wi-Fi.

## Hardware

- Raspberry Pi 2B
- MicroSD card (8GB+, Class 10 / A1)
- 5V 2A micro-USB power supply
- USB Wi-Fi adapter (RTL8188) or Ethernet cable
- Xbox 360 Big Button IR buzzer set (4 buzzers + USB receiver dongle)

Optional:
- LED (5mm, any color)
- 330Ω - 470Ω resistor (to protect the LED)
- Momentary push (NO) button
- Jumper wires

## Wiring

```
           ━━━━━━━━━━━━━┓
              ┌───────┐ ┃
              │ 1 | 2 │ ┃
              │ 3 | 4 │ ┃
GPIO3 [Button]──5 | 6──[Button] GND (pin 6)
              │ 7 | 8 │ ┃
    GND [LED]───9 | 10│ ┃
 GPIO17 [LED]──11 | 12│ ┃
              │13 | 14│ ┃
                [...] │ ┃
              │39 | 40│ ┃
              └───────┘ ┃
                        ┃

```

### Shutdown / Restart Button

Connect between **GPIO 3 (pin 5)** and **GND (pin 6)**.

> GPIO 3 has the special property of waking the RPi from a powered-off state — pressing the button will also power the Pi back on.

```
 ┌────────┐
 │ Button │
 └──┬──┬──┘
    │  └──── GPIO 3 (pin 5)
    └─────── GND (pin 6)
```

### Activity LED

Connect between **GPIO 17 (pin 11)** and **GND (pin 9)**, with a resistor in series.

```
 ┌──────────────────────┐
 │         LED          │
 └───┬────────────┬─────┘
  Anode (+)   Cathode (-)
  (long leg)  (short leg)
     │            │
 ┌───┴───────┐    │
 │ 330Ω/470Ω │    │
 │  resistor │    └──── GND (pin 9)
 └───┬───────┘
     └───────────────── GPIO 17 (pin 11)
```


## Software installation

### Flash the OS

Use **[Raspberry Pi Imager](https://www.raspberrypi.com/software/)** and select **Raspberry Pi OS Lite (32-bit)**.

In the advanced settings (⚙️):
- Set a hostname (e.g. `RPi2-BB`)
- Enable SSH
- Set a username and password

### First boot & SSH

Connect the RPi to your machine via Ethernet – on macOS:
- Network → manual IPv4 Ethernet `192.168.10.1` (for e.g.), mask `255.255.255.0`, router empty.
- `netstat -rn | grep 192.168.10` to check for `enX` is created for this subnetwork.

Then connect to the RPi via SSH
```bash
ssh your_username@RPi2-BB.local
```

### Update and install dependencies

```bash
sudo apt update && sudo apt upgrade -y
sudo apt install python3-pip python3-rpi.gpio evtest joystick
pip install evdev python-socketio[asyncio_client] gpiozero --break-system-packages
```

### Install the xbox360bb driver

```bash
sudo apt install linux-headers-rpi-v7 build-essential
cd /usr/src
git clone https://github.com/micolous/xbox360bb.git
cd /usr/src/xbox360bb
# Edit the source file before building if you get compilation errors:
# replace strlcpy → strncpy and strlcat → strncat
sudo make && sudo make install
modprobe -v xbox360bb
```

If you use `6.12.75+rpt-rpi-v7` kernel, you can use the provided `xbox360bb.ko` instead. Check kernel version with `uname -r`, then:
```
scp xbox360bb.ko your_username@RPi2-BB.local:~/Documents/
sudo mv ~/Documents/xbox360bb.ko /lib/modules/6.12.75+rpt-rpi-v7/kernel/drivers/misc/
```
> run `scp` locally from the repo folder (not via SSH)

Check installation:
```bash
cat /proc/bus/input/devices # List devices
jstest /dev/input/js0 # / js1 / js2…
evtest /dev/input/event3 # / event4…
python3 ~/Documents/buzzer-test-***.py # For testing
```

Add the module to load at boot:
```bash
sudo depmod -a
echo "xbox360bb" | sudo tee -a /etc/modules
# Test after reboot: lsmod | grep xbox360bb
```

Then remove build tools to keep the system clean:
```bash
sudo apt remove --purge build-essential make gcc
sudo apt autoremove --purge
```

### Lock kernel and disable automatic updates

Lock the kernel to prevent breaking the module after an update:
```bash
sudo apt-mark hold linux-image-rpi-v7
sudo apt-mark hold linux-headers-rpi-v7
```

Disable updates:
```bash
sudo systemctl disable apt-daily.service
sudo systemctl disable apt-daily-upgrade.service
sudo systemctl disable apt-daily.timer
sudo systemctl disable apt-daily-upgrade.timer
```

### Setup executables and services

Copy files to the RPi – from your machine:
```bash
scp network-setup.sh buzzers.py pi-button.py network-setup.service buzzers.service pi-button.service your_username@RPi2-BB.local:~/Documents/
```
> run `scp` locally from the repo folder (not via SSH)

Copy `_PI-BUZZERS.conf` to the boot partition (root of the SD card), visible as `bootfs` in Finder / Explorer.

Make the network shell script executable and enable WiFi:
```bash
chmod +x ~/Documents/network-setup.sh
sudo nmcli radio wifi on
```
The script creates the _Ethernet_ and _WiFi_ connection. Check it with:
```bash
nmcli connection show
nmcli connection show "Ethernet"
sudo nmcli connection modify "NOM_SSID" connection.id "WiFi" # for example
```

Then install systemd services:
```bash
cd ~/Documents/
sudo mv network-setup.service buzzers.service pi-button.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable network-setup.service buzzers.service pi-button.service
```
Checks / restart:
`sudo systemctl status xxx.service`
`sudo systemctl restart xxx.service`
`sudo systemctl daemon-reload`

Configure boot to console if you did not installed Lite:
```bash
sudo raspi-config
```
Or _System Options_ → _Boot / Auto Login_ → _Console Autologin_
> Back to GUI if installed with the OS: `sudo raspi-config`

Show service logs on boot:
Add to .bashrc `nano ~/.bashrc`:
```bash
journalctl -f -n 100 -u network-setup.service -u pi-button.service -u buzzers.service
```

And reboot to check everything's fine:
```bash
sudo reboot
```


## Usage

### Conf file

Edit `_PI-BUZZERS.conf` at the root of the SD card (visible from any OS via Finder / Explorer) directly from your machine with a SD card reader.

- `SIO_CONNECT_COMMAND`: connection command to send to Quiz
- `SIO_PRESS_COMMAND`: buzzer press command to send to Quiz
- `RPI_ETHERNET_IP` / `RPI_WIFI_IP`: static device IP / leave empty for DHCP
- `SERVER_ETHERNET_URL` / `SERVER_WIFI_URL`: URL of the Node.js Quiz Socket.io server
- `WIFI_SSID` / `WIFI_PASSWORD`: WiFi credentials

If an Ethernet cable is plugged in at boot, Ethernet is used. Otherwise Wi-Fi is used.

### Switch on

- Plug in either ethernet cable or WiFi adapter
- Plug in the USB receiver(s)
- Then plug in the power adapter and wait for ~ 10 sec before testing the buzzers

Green light solid on means everything is ready and connected to the server.  
The GPIO-connected LED blink when a buzzer is pressed.

> When a buzzer is pressed, the data sent is:
> ```json
> {
> 	buzzer: "xbox_bb_green"/"xbox_bb_red"/"ps3_wbuzz_0"/"ps3_wbuzz_1"/…,
> 	button: "buzz"/"a"/"b"/"yellow"/"orange"/… 
> }
> ```

### Shutdown

**Before unplugging the power, shut down by pressing the button for 2 seconds.**
The green light starts to flicker and then stays off. The red light stays on as long as the power is connected.  
Pressing the button again will power the RPi back on (GPIO 3 wake feature).

You can also power off via SSH:
```bash
ssh your_username@RPi2-BB.local sudo poweroff
```


## Troubleshooting

**Buzzers not detected** — Make sure the USB receiver dongle is plugged in before boot. The script scans for buzzers every 5 seconds automatically, but a short button press re-scans without rebooting.

**Driver not loading** — If the kernel was updated, the module needs to be recompiled. Reinstall `linux-headers-rpi-v7`, run `make && make install` again in the driver source directory, then `sudo depmod -a`.

**Cannot connect to server** — The script retries every 5 seconds automatically. Make sure the server is running and the URL in `_PI-BUZZERS.conf` is correct. Button presses are still logged locally even without a server connection.
