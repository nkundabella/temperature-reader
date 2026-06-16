# Nkunda Isabella · Temperature Display & MQTT Monitoring

**Embedded system:** DHT11 → Arduino Uno → I2C LCD + USB Serial → PC → MQTT Broker → Web Dashboard

---

## ⚠️ Critical Wiring Fix

**DHT11 VCC must be connected to 5V, NOT 3.3V.**
Using 3.3V causes the sensor to return NaN, producing the error output:
`{"temperature_c":null,"status":"error"}`

---

## System Flow

```
DHT11 Sensor → Arduino Uno → 16×2 LCD  (display)
                           ↓
                        USB Serial (9600 baud)
                           ↓
                      PC serial_bridge.py
                           ↓
                     MQTT Broker (VPS)
                     Topic: nkunda-isabella/temperature/live
                           ↓
                    dashboard/index.html
                    (real-time web dashboard)
```

---

## Part 1 — Arduino Setup

### Required Libraries (Arduino IDE → Manage Libraries)
- **DHT sensor library** by Adafruit
- **Adafruit Unified Sensor** (dependency)
- **LiquidCrystal I2C** by Frank de Brabander

### Wiring

| Component | Pin | Arduino Uno |
|-----------|-----|-------------|
| DHT11 VCC | + | **5V** ← use 5V, not 3.3V |
| DHT11 GND | - | GND |
| DHT11 DATA | out | **D2** |
| LCD VCC | + | **5V** |
| LCD GND | - | GND |
| LCD SDA | SDA | **A4** |
| LCD SCL | SCL | **A5** |

### Upload Steps
1. Open `arduino/temperature_display/temperature_display.ino`
2. Board: **Arduino Uno** · Port: correct COM port
3. Upload — LCD should show **Nkunda Isabella** on row 1, temperature on row 2

---

## Part 2 — PC Client Setup

```powershell
cd pc_client
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy config.example.env .env
```

Edit `.env`:
```env
SERIAL_PORT=COM3
SERIAL_BAUD=9600
MQTT_BROKER=your.vps.ip.or.domain
MQTT_PORT=1883
MQTT_TOPIC=nkunda-isabella/temperature/live
MQTT_TOPIC_LOG=nkunda-isabella/temperature/log
```

Run the bridge:
```powershell
python serial_bridge.py
```

---

## Part 3 — Dashboard

1. Open `dashboard/index.html` in **any browser** (no web server needed — just double-click it)
2. Edit the config at the top of the `<script>` block:
   ```js
   const CONFIG = {
     broker : "your.vps.ip.or.domain",   // ← your VPS IP
     port   : 9001,                        // ← WebSocket port (Mosquitto default)
     topic  : "nkunda-isabella/temperature/live",
   };
   ```
3. The dashboard connects over MQTT WebSocket and shows:
   - Live temperature arc gauge
   - Humidity bar
   - Min / Max / Reading count statistics
   - Scrolling live chart (last 30 readings)
   - Timestamped reading log

> **Note:** Your MQTT broker (Mosquitto) must have WebSocket support enabled on port 9001.
> Add to `mosquitto.conf`:
> ```
> listener 9001
> protocol websockets
> ```

---

## Communication Names

| Link | Protocol | Details |
|------|----------|---------|
| Arduino → PC | **USB Serial (UART)** | 9600 baud, 8N1, JSON lines |
| PC → MQTT Broker | **MQTT over TCP** | Port 1883 |
| Browser → MQTT Broker | **MQTT over WebSocket** | Port 9001 |
| MQTT publish topic | `nkunda-isabella/temperature/live` | Live readings (retained) |
| MQTT log topic | `nkunda-isabella/temperature/log` | All readings (not retained) |

### Serial Message Format
```json
{"temperature_c":24.5,"humidity":58.0,"status":"ok"}
```

### MQTT Message Format
```json
{
  "temperature_c": 24.5,
  "humidity": 58.0,
  "timestamp": "2026-06-16T12:34:56.789Z",
  "candidate": "Nkunda Isabella",
  "source": "arduino_uno"
}
```

---

## Project Structure

```
temp-reading/
├── arduino/
│   └── temperature_display/
│       └── temperature_display.ino   ← Arduino sketch
├── pc_client/
│   ├── serial_bridge.py              ← reads serial, publishes to MQTT
│   ├── requirements.txt
│   └── config.example.env
├── dashboard/
│   └── index.html                    ← real-time web dashboard
├── docs/
│   └── architecture.md
└── README.md
```

---

## Troubleshooting

| Problem | Fix |
|---------|-----|
| `{"temperature_c":null,"status":"error"}` | DHT11 wired to 3.3V → move to **5V** |
| LCD blank | Adjust contrast pot on I2C backpack; try address `0x3F` |
| Serial bridge can't open port | Check COM port in Device Manager |
| Dashboard says "Connecting…" | Check broker IP/port; ensure WebSocket listener on port 9001 |
