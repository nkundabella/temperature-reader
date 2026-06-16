# System Architecture — Nkunda Isabella

## Data Flow

```mermaid
flowchart LR
    TS[DHT11 Sensor\n5V · GND · D2] --> AU[Arduino Uno]
    AU --> LCD[16x2 I2C LCD\nRow 1: Name\nRow 2: Temperature]
    AU --> USB[USB Serial\n9600 baud · JSON]
    USB --> PC[PC · serial_bridge.py\nSerial RX + MQTT TX]
    PC --> BROKER[MQTT Broker · VPS\nTCP port 1883]
    BROKER --> DASH[Web Dashboard\ndashboard/index.html\nWebSocket port 9001]
```

## Block Diagram

```
+------------------+        I2C (A4/A5)      +------------------+
|   DHT11 Sensor   |                          |  16x2 LCD Module |
|   VCC → 3.3':::::::::::::::::::::::::::::::::::::::::::::;;;;V ✓    |                          |  I2C Backpack    |
|   DATA → D2      |                          +--------+---------+
+--------+---------+                                   ^
         | D2                                          | SDA/SCL
         v                                             |
+--------------------------------------------------------+
|                    Arduino Uno                         |
|  - Read DHT11 temperature + humidity every 2 s         |
|  - Display candidate name on LCD row 1 (scroll >16ch) |
|  - Display temperature on LCD row 2                    |
|  - Send JSON over USB serial: 9600 baud               |
+---------------------------+----------------------------+
                            |
                     USB Serial · 9600 baud
                     {"temperature_c":24.5,"humidity":58.0,"status":"ok"}
                            |
                            v
+--------------------------------------------------------+
|              PC · serial_bridge.py                     |
|  - Read serial JSON lines                              |
|  - Print live readings to terminal                     |
|  - Publish to MQTT: nkunda-isabella/temperature/live   |
+---------------------------+----------------------------+
                            |
                    MQTT over TCP · port 1883
                            |
                            v
+--------------------------------------------------------+
|              MQTT Broker (VPS)                         |
|  Topic: nkunda-isabella/temperature/live  (retained)   |
|  Topic: nkunda-isabella/temperature/log               |
+---------+----------------------------------------------+
          |
  MQTT over WebSocket · port 9001
          |
          v
+--------------------------------------------------------+
|         dashboard/index.html (browser)                 |
|  - Subscribes to nkunda-isabella/temperature/live      |
|  - Live arc gauge · humidity bar                       |
|  - Min/Max/Count stats                                 |
|  - Scrolling temperature chart (30 readings)           |
|  - Timestamped reading log                             |
+--------------------------------------------------------+
```

## Communication Names

| Link | Protocol | Settings |
|------|----------|----------|
| DHT11 → Arduino | 1-wire digital | Single data wire, D2 |
| Arduino → LCD | I2C | A4 (SDA), A5 (SCL), address 0x27 |
| Arduino → PC | **USB Serial (UART)** | 9600 baud, 8N1, JSON lines |
| PC → MQTT Broker | **MQTT over TCP** | Port 1883 |
| Browser → MQTT Broker | **MQTT over WebSocket** | Port 9001 |
| MQTT live topic | `nkunda-isabella/temperature/live` | Retained, QoS 0 |
| MQTT log topic | `nkunda-isabella/temperature/log` | Not retained, QoS 0 |

## Assignment Checklist

- [x] **(a)** System architecture diagram (this document)
- [x] **(b)** Arduino program — temperature reading, I2C LCD, serial TX
- [x] **(c)** Horizontal scrolling when name exceeds 16 characters
- [x] **(d)** PC-side program: serial read, MQTT publish, real-time display
- [x] **(d+)** Real-time web dashboard with live chart and log
- [x] **(e)** Serial port name + MQTT topic documented above
