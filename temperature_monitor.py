#!/usr/bin/env python3
"""
PC-side monitor: reads temperature JSON from Arduino serial,
displays values in real time, and publishes to the MQTT broker.

Run on the PC where the Arduino is connected via USB.
"""

from __future__ import annotations

import json
import sys
import time
from datetime import datetime, timezone

import paho.mqtt.client as mqtt
import serial

# ---------------------------------------------------------------------------
# Configuration — edit these before running
# ---------------------------------------------------------------------------
SERIAL_PORT = "COM3"
SERIAL_BAUD = 9600

MQTT_BROKER = "157.173.101.159"
MQTT_PORT = 1883
MQTT_TOPIC = "nkunda-isabella/temperature/live"
MQTT_CLIENT_ID = "isabella-temp-monitor"

CANDIDATE_NAME = "Nkunda Isabella"


def connect_mqtt() -> mqtt.Client:
    client = mqtt.Client(
        callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
        client_id=MQTT_CLIENT_ID,
    )
    print(f"[MQTT] Connecting to {MQTT_BROKER}:{MQTT_PORT} ...")
    client.connect(MQTT_BROKER, MQTT_PORT, keepalive=60)
    client.loop_start()
    print(f"[MQTT] Connected. Publishing to: {MQTT_TOPIC}")
    return client


def open_serial() -> serial.Serial:
    print(f"[SER]  Opening {SERIAL_PORT} @ {SERIAL_BAUD} baud ...")
    ser = serial.Serial(SERIAL_PORT, SERIAL_BAUD, timeout=1)
    time.sleep(2)
    print("[SER]  Port ready.")
    return ser


def parse_line(line: str) -> dict | None:
    line = line.strip()
    if not line or line == "READY":
        return None
    try:
        payload = json.loads(line)
    except json.JSONDecodeError:
        return None
    if payload.get("status") != "ok":
        return None
    if payload.get("temperature_c") is None:
        return None
    return payload


def main() -> int:
    print("=" * 60)
    print("  Nkunda Isabella — Temperature Monitor")
    print("=" * 60)
    print(f"  Serial : {SERIAL_PORT} @ {SERIAL_BAUD} baud")
    print(f"  Broker : {MQTT_BROKER}:{MQTT_PORT}")
    print(f"  Topic  : {MQTT_TOPIC}")
    print("  Press Ctrl+C to stop.")
    print("=" * 60)

    client = connect_mqtt()
    ser = open_serial()

    try:
        while True:
            raw = ser.readline().decode("utf-8", errors="ignore")
            if not raw:
                continue

            parsed = parse_line(raw)
            if parsed is None:
                continue

            temp_c = float(parsed["temperature_c"])
            humidity = parsed.get("humidity")
            now_iso = datetime.now(timezone.utc).isoformat()
            timestamp = datetime.now().strftime("%H:%M:%S")

            print(f"[{timestamp}]  Temp: {temp_c:.1f} °C  |  Humidity: {humidity}%")

            payload = json.dumps({
                "temperature_c": round(temp_c, 1),
                "humidity": humidity,
                "timestamp": now_iso,
                "candidate": CANDIDATE_NAME,
                "source": "arduino_uno",
            })
            client.publish(MQTT_TOPIC, payload, qos=0, retain=True)

    except KeyboardInterrupt:
        print("\n[INFO] Stopped by user.")
    finally:
        ser.close()
        client.loop_stop()
        client.disconnect()

    return 0


if __name__ == "__main__":
    sys.exit(main())
