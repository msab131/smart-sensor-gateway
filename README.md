# Smart Sensor Gateway

Voor dit project heb ik een eenvoudige IoT-gateway opgezet met Docker. Een Python-script simuleert een gamepad, stuurt de data via MQTT naar Node-RED, filtert foute metingen eruit en slaat de bruikbare data op in InfluxDB.

## Architectuur

De data loopt via deze stappen:

`Sensor simulator (Python)` -> `Mosquitto (MQTT broker)` -> `Node-RED` -> `InfluxDB`

Daarnaast draait **Portainer** mee in dezelfde stack om alle containers makkelijk te bekijken en te beheren.

### Gebruikte tools
* Docker & Docker Compose
* Python 3.11 (`paho-mqtt<2.0.0`)
* Eclipse Mosquitto 2
* Node-RED (met `node-red-contrib-influxdb`)
* InfluxDB 2.7
* Portainer
* GitHub Actions (CI)

## Projectstructuur

```text
smart-sensor-gateway/
├── .github/workflows/ci-cd.yml
├── mosquitto/config/mosquitto.conf
├── nodered/flows.json
├── sensor-simulator/
│   ├── Dockerfile
│   ├── requirements.txt
│   └── sensor.py
├── .env.example
├── .gitignore
├── docker-compose.yml
└── README.md
```

## Lokaal starten

1. **Maak een `.env`-bestand aan** op basis van `.env.example`:
   ```bash
   cp .env.example .env
   ```
   *(In PowerShell: `Copy-Item .env.example .env`)*

2. **Vul je eigen waarden in `.env` in:**
   * `INFLUX_USERNAME`
   * `INFLUX_PASSWORD`
   * `INFLUX_ORG`
   * `INFLUX_BUCKET` (bijv. `sensordata`)
   * `INFLUX_TOKEN`

   Het `.env`-bestand staat in `.gitignore` zodat wachtwoorden en tokens niet op GitHub terechtkomen.

3. **Start de containers:**
   ```bash
   docker compose up -d --build
   ```

4. **Controleer of alles draait:**
   ```bash
   docker compose ps
   ```

### Webinterfaces & poorten
* **Mosquitto (MQTT):** poort `1883`
* **Node-RED:** `http://localhost:1880`
* **InfluxDB:** `http://localhost:8086`
* **Portainer:** `http://localhost:9000` (of `https://localhost:9443`)

*(Gebruik je de eerste keer een lege Node-RED? Importeer dan `nodered/flows.json` via het menu rechtsboven -> Import.)*

## MQTT topics & data

De simulator stuurt elke 2 seconden JSON-berichten naar Mosquitto op twee topics:

* **`gamepad/joystick/xy`**
  ```json
  {"controller": "gamepad1", "x": 0.42, "y": -0.18, "time": "14:25:10"}
  ```
* **`gamepad/buttons/status`**
  ```json
  {"controller": "gamepad1", "A": 1, "B": 0, "time": "14:25:10"}
  ```

### Filtering van foute waarden
Om te testen of de dataverwerking goed omgaat met slechte sensordata, stuurt `sensor.py` in ongeveer **10% van de berichten** een ongeldige waarde mee (`x = 999.0`). In Node-RED worden die uitschieters eruit gefilterd voordat de data naar InfluxDB wordt geschreven, zodat de grafieken niet vervuild raken.

## InfluxDB dashboard

De gefilterde metingen komen terecht in de bucket **`sensordata`**. Op het dashboard staan 4 grafieken:

* **Live Joystick:** live waarden van de x- en y-as
* **Live Buttons:** status van knop A en B
* **Promedio 1 hora:** gemiddelde over het laatste uur
* **Promedio 24 horas:** gemiddelde over de laatste 24 uur

## CI pipeline (GitHub Actions)

Bij elke push naar `main` draait de workflow in `.github/workflows/ci-cd.yml`. Het **`build-and-test`** deel controleert automatisch:

1. Codekwaliteit van `sensor-simulator/sensor.py` met `flake8 --max-line-length=120`
2. Of de `docker-compose.yml` geldig is
3. Of de Docker image van de Python-simulator zonder fouten gebouwd kan worden

