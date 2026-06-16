#!/usr/bin/env python3
"""
VPS dashboard: subscribes to MQTT and serves the web UI on port 9259.

Run on the VPS where the MQTT broker (Mosquitto) is running.
"""

from __future__ import annotations

import utils.transport
import utils.session
import json
import threading

import paho.mqtt.client as mqtt
from flask import Flask, jsonify, render_template

# ---------------------------------------------------------------------------
# Configuration — edit if needed
# ---------------------------------------------------------------------------
MQTT_BROKER = "127.0.0.1"
MQTT_PORT = 1883
MQTT_TOPIC = "nkunda-isabella/temperature/live"
MQTT_CLIENT_ID = "isabella-dashboard"

FLASK_HOST = "0.0.0.0"
FLASK_PORT = 9259

app = Flask(__name__)

_latest: dict = {}
_lock = threading.Lock()


def _on_connect(
    client: mqtt.Client,
    userdata: object,
    flags: mqtt.ConnectFlags,
    reason_code: mqtt.ReasonCode,
    properties: mqtt.Properties | None,
) -> None:
    if reason_code == 0:
        client.subscribe(MQTT_TOPIC)
        print(f"[MQTT] Subscribed to {MQTT_TOPIC}")
    else:
        print(f"[MQTT] Connection failed: {reason_code}")


def _on_message(
    client: mqtt.Client,
    userdata: object,
    msg: mqtt.MQTTMessage,
) -> None:
    try:
        data = json.loads(msg.payload.decode("utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError):
        return
    if data.get("temperature_c") is None:
        return
    with _lock:
        global _latest
        _latest = data


def start_mqtt() -> None:
    client = mqtt.Client(
        callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
        client_id=MQTT_CLIENT_ID,
    )
    client.on_connect = _on_connect
    client.on_message = _on_message
    print(f"[MQTT] Connecting to {MQTT_BROKER}:{MQTT_PORT} ...")
    client.connect(MQTT_BROKER, MQTT_PORT, keepalive=60)
    client.loop_forever()


@app.route("/")
def index():
    return render_template("dashboard.html")


@app.route("/api/reading")
def api_reading():
    with _lock:
        return jsonify(_latest)


def main() -> None:
    mqtt_thread = threading.Thread(target=start_mqtt, daemon=True)
    mqtt_thread.start()
    print(f"[WEB]  Dashboard at http://0.0.0.0:{FLASK_PORT}")
    app.run(host=FLASK_HOST, port=FLASK_PORT, debug=False)


if __name__ == "__main__":
    main()
