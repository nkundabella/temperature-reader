#!/usr/bin/env python3
"""
PC-side bridge: reads temperature JSON from Arduino serial port
and publishes to the MQTT broker.

"""

from __future__ import annotations

import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import paho.mqtt.client as mqtt
import serial
from dotenv import load_dotenv


# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------

def load_config() -> dict:
    env_path     = Path(__file__).resolve().parent / ".env"
    example_path = Path(__file__).resolve().parent / "config.example.env"

    if env_path.exists():
        load_dotenv(env_path)
    elif example_path.exists():
        load_dotenv(example_path)
        print("[INFO] Using config.example.env — copy it to .env and edit your settings.")
    else:
        load_dotenv()

    return {
        "serial_port"    : os.getenv("SERIAL_PORT",     "COM3"),
        "serial_baud"    : int(os.getenv("SERIAL_BAUD", "9600")),
        "mqtt_broker"    : os.getenv("MQTT_BROKER",     "localhost"),
        "mqtt_port"      : int(os.getenv("MQTT_PORT",   "1883")),
        "mqtt_username"  : os.getenv("MQTT_USERNAME",   ""),
        "mqtt_password"  : os.getenv("MQTT_PASSWORD",   ""),
        # Isabella-specific topic names
        "mqtt_topic"     : os.getenv("MQTT_TOPIC",      "nkunda-isabella/temperature/live"),
        "mqtt_topic_log" : os.getenv("MQTT_TOPIC_LOG",  "nkunda-isabella/temperature/log"),
        "mqtt_client_id" : os.getenv("MQTT_CLIENT_ID",  "isabella-temp-bridge"),
    }


# ---------------------------------------------------------------------------
# MQTT
# ---------------------------------------------------------------------------

def connect_mqtt(cfg: dict) -> mqtt.Client:
    client = mqtt.Client(
        callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
        client_id=cfg["mqtt_client_id"],
    )
    if cfg["mqtt_username"]:
        client.username_pw_set(cfg["mqtt_username"], cfg["mqtt_password"] or None)

    print(f"[MQTT] Connecting to {cfg['mqtt_broker']}:{cfg['mqtt_port']} ...")
    client.connect(cfg["mqtt_broker"], cfg["mqtt_port"], keepalive=60)
    client.loop_start()
    print(f"[MQTT] Connected. Publishing to: {cfg['mqtt_topic']}")
    return client


# ---------------------------------------------------------------------------
# Serial
# ---------------------------------------------------------------------------

def open_serial(cfg: dict) -> serial.Serial:
    print(f"[SER]  Opening {cfg['serial_port']} @ {cfg['serial_baud']} baud ...")
    ser = serial.Serial(cfg["serial_port"], cfg["serial_baud"], timeout=1)
    time.sleep(2)          # let Arduino reset after DTR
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


# ---------------------------------------------------------------------------
# Main loop
# ---------------------------------------------------------------------------

def main() -> int:
    cfg = load_config()

    print("=" * 60)
    print("  Nkunda Isabella — Temperature Serial Bridge")
    print("=" * 60)
    print(f"  Serial : {cfg['serial_port']} @ {cfg['serial_baud']} baud")
    print(f"  Topic  : {cfg['mqtt_topic']}")
    print("  Press Ctrl+C to stop.")
    print("=" * 60)

    client = connect_mqtt(cfg)
    ser    = open_serial(cfg)
    topic  = cfg["mqtt_topic"]
    topic_log = cfg["mqtt_topic_log"]

    try:
        while True:
            raw = ser.readline().decode("utf-8", errors="ignore")
            if not raw:
                continue

            parsed = parse_line(raw)
            if parsed is None:
                continue

            temp_c    = float(parsed["temperature_c"])
            humidity  = parsed.get("humidity")
            now_iso   = datetime.now(timezone.utc).isoformat()
            timestamp = datetime.now().strftime("%H:%M:%S")

            # Real-time display
            print(f"[{timestamp}]  Temp: {temp_c:.1f} °C  |  Humidity: {humidity}%")

            # Publish live reading (dashboard subscribes here)
            live_payload = json.dumps({
                "temperature_c" : round(temp_c, 1),
                "humidity"      : humidity,
                "timestamp"     : now_iso,
                "candidate"     : "Nkunda Isabella",
                "source"        : "arduino_uno",
            })
            client.publish(topic, live_payload, qos=0, retain=True)

            # Also publish to the log topic (retained=False, good for history)
            client.publish(topic_log, live_payload, qos=0, retain=False)

    except KeyboardInterrupt:
        print("\n[INFO] Stopped by user.")
    finally:
        ser.close()
        client.loop_stop()
        client.disconnect()

    return 0


if __name__ == "__main__":
    sys.exit(main())
