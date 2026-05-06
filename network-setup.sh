#!/bin/bash

chmod a+w /sys/class/leds/ACT/brightness
chmod a+w /sys/class/leds/ACT/trigger

source /boot/firmware/_PI-BUZZERS.conf

get_ip() {
	ip addr show $1 | grep "inet " | awk '{print $2}' | cut -d/ -f1
}

nmcli connection down "Ethernet" 2>/dev/null
nmcli connection down "WiFi" 2>/dev/null

carrier=$(cat /sys/class/net/eth0/carrier 2>/dev/null)

if [ "$carrier" = "1" ]; then
	if ! nmcli connection show "Ethernet" &>/dev/null; then
		nmcli connection add type ethernet connection.id "Ethernet" ifname eth0
	fi
	if [ -z "$RPI_ETHERNET_IP" ]; then
		nmcli connection modify "Ethernet" ipv4.method auto
		nmcli connection up "Ethernet"
		IP=$(get_ip eth0)
	else
		nmcli connection modify "Ethernet" ipv4.method manual ipv4.addresses "$RPI_ETHERNET_IP/24"
		nmcli connection up "Ethernet"
		IP=$RPI_ETHERNET_IP
	fi
	echo "SERVER_URL=$SERVER_ETHERNET_URL" > /tmp/buzzer-env
	echo "Connection set up via ethernet at $IP"
else
	if ! nmcli connection show "WiFi" &>/dev/null; then
		nmcli connection add type wifi ssid "$WIFI_SSID" wifi-sec.key-mgmt wpa-psk wifi-sec.psk "$WIFI_PASSWORD" connection.id "WiFi" ifname wlan0
	else
		nmcli connection modify "WiFi" 802-11-wireless.ssid "$WIFI_SSID" wifi-sec.key-mgmt wpa-psk wifi-sec.psk "$WIFI_PASSWORD"
	fi
	if [ -z "$RPI_WIFI_IP" ]; then
		nmcli connection up "WiFi"
		IP=$(get_ip wlan0)
	else
		nmcli connection modify "WiFi" ipv4.method manual ipv4.addresses "$RPI_WIFI_IP/24"
		nmcli connection up "WiFi"
		IP=$RPI_WIFI_IP
	fi
	echo "SERVER_URL=$SERVER_WIFI_URL" > /tmp/buzzer-env
	echo "Connection set up via WiFi ($WIFI_SSID) at $IP"
fi
