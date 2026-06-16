# System Architecture — Nkunda Isabella

![System architecture diagram](system_architecture.png)

## Data Flow

```mermaid
flowchart LR
    TS[DHT11 Sensor] --> AU[Arduino Uno]
    AU --> LCD[16x2 I2C LCD]
    AU --> USB[USB Serial 9600 baud JSON]
    USB --> PC[PC temperature_monitor.py]
    PC --> BROKER[MQTT Broker VPS port 1883]
    BROKER --> DASH[VPS dashboard.py port 9259]
    BROKER --> SUB[mosquitto_sub verify]
```

## Block Diagram

```
+------------------+        I2C (A4/A5)      +------------------+
|   DHT11 Sensor   |                          |  16x2 LCD Module |
|   VCC → 5V       |                          |  I2C Backpack    |
|   DATA → D2      |                          +--------+---------+
+--------+---------+                                   ^
         | D2                                          | SDA/SCL
         v                                             |
+--------------------------------------------------------+
|                    Arduino Uno                         |
|  - Read DHT11 temperature every 2 s                    |
|  - Display candidate name on LCD row 1 (scroll >16ch)  |
|  - Display temperature on LCD row 2                    |
|  - Send JSON over USB serial: 9600 baud                |
+---------------------------+----------------------------+
                            |
                     USB Serial · 9600 baud
                     {"temperature_c":24.5,"humidity":58.0,"status":"ok"}
                            |
                            v
+--------------------------------------------------------+
|         PC · temperature_monitor.py                    |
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
+---------+----------------------------------------------+
          |
          v
+--------------------------------------------------------+
|         VPS · dashboard.py (Flask port 9259)           |
|  - Subscribes to MQTT topic                            |
|  - Serves web dashboard at http://VPS:9259             |
+--------------------------------------------------------+
```

## Communication Names

| Link | Protocol | Settings |
|------|----------|----------|
| DHT11 → Arduino | 1-wire digital | Data wire on D2 |
| Arduino → LCD | I2C | A4 (SDA), A5 (SCL), address 0x27 |
| Arduino → PC | **USB Serial (UART)** | 9600 baud, 8N1, JSON lines |
| PC → MQTT Broker | **MQTT over TCP** | Port 1883 |
| Browser → Dashboard | **HTTP** | VPS port 9259 |
| MQTT topic | `nkunda-isabella/temperature/live` | Retained, QoS 0 |

## Assignment Checklist

- [x] **(a)** System architecture diagram (this document)
- [x] **(b)** Arduino program — temperature reading, I2C LCD, serial TX
- [x] **(c)** Horizontal scrolling when name exceeds 16 characters
- [x] **(d)** PC-side program: serial read, MQTT publish, real-time display
- [x] **(e)** Serial port name + MQTT topic documented above
