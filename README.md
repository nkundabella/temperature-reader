Temperature Display & MQTT Monitoring

**Embedded system:** DHT11 → Arduino Uno → I2C LCD + USB Serial → PC → MQTT Broker → Flask Dashboard (VPS :9259)

---

## System Flow

```
DHT11 → Arduino Uno → LCD + USB Serial (9600)
                           ↓
              PC: temperature_monitor.py
                           ↓
              MQTT Broker (VPS :1883)
                           ↓
              VPS: dashboard.py (:9259)
```

---

## Project Structure

```
temperature-reading/
├── temperature_display.ino      # Arduino sketch (Part 1)
├── temperature_monitor.py       # PC: serial read + MQTT publish (Part 2)
├── dashboard.py                 # VPS: Flask UI on port 9259
├── dashboard.html               # Web dashboard (your CSS)
├── architecture.md              # Part (a) diagram
├── system_architecture.png      # Part (b) diagram
├── WIN_20260616_11_57_41_Pro.jpg
├── requirements.txt
└── README.md
```

---

## Part 1 — Arduino

### Libraries (Arduino IDE → Manage Libraries)
- DHT sensor library (Adafruit)
- Adafruit Unified Sensor
- LiquidCrystal I2C (Frank de Brabander)

### Wiring

| Component | Arduino Uno |
|-----------|-------------|
| DHT11 VCC | **3.3V** |
| DHT11 GND | GND |
| DHT11 DATA | **D2** |
| LCD VCC | 5V |
| LCD GND | GND |
| LCD SDA | A4 |
| LCD SCL | A5 |

### Upload
1. Open `temperature_display.ino`
2. Board: Arduino Uno · Port: your COM port
3. Upload — row 1 shows name (scrolls if >16 chars), row 2 shows temperature

---

## Part 2 — PC Monitor

Edit the top of `temperature_monitor.py`:

```python
SERIAL_PORT = "COM3"              # your Arduino COM port
MQTT_BROKER = "157.173.101.159"   # your VPS IP
MQTT_TOPIC  = "nkunda-isabella/temperature/live"
```

Install and run:

```powershell
pip install -r requirements.txt
python temperature_monitor.py
```

Terminal prints live readings and publishes to MQTT on port **1883**.

---

## Part 3 — VPS Dashboard

On the VPS (where Mosquitto runs):

```bash
pip install -r requirements.txt
python dashboard.py
```

Open: `http://157.173.101.159:9259`

Ensure port **9259** is open in your firewall.

---

## Verify MQTT

```bash
mosquitto_sub -h 157.173.101.159 -p 1883 -t "nkunda-isabella/temperature/live" -v
```

If this shows JSON every ~2 s, MQTT is working. The dashboard reads the same topic.

---

## Communication Names

| Link | Details |
|------|---------|
| Arduino → PC | USB Serial, **9600 baud**, JSON |
| PC → Broker | MQTT TCP, port **1883** |
| Browser → Dashboard | HTTP, port **9259** |
| MQTT topic | `nkunda-isabella/temperature/live` |

### Serial format
```json
{"temperature_c":24.5,"humidity":58.0,"status":"ok"}
```

### MQTT payload
```json
{
  "temperature_c": 24.5,
  "humidity": 58.0,
  "timestamp": "2026-06-16T12:34:56.789Z",
  "candidate": "Nkunda Isabella Akamanzi",
  "source": "arduino_uno"
}
```

---

## Troubleshooting

| Problem | Fix |
|---------|-----|
| LCD blank | Adjust contrast; try I2C address `0x3F` |
| Cannot open COM port | Check Device Manager for correct port |
| mosquitto_sub shows nothing | Run `temperature_monitor.py` on PC with Arduino connected |
| Dashboard empty | Run `dashboard.py` on VPS; open port 9259 |