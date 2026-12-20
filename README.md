# Smart Sensor Gateway

Containergebaseerde IoT-gateway opgezet met Docker Compose. Een Python-script simuleert een gamepad (joystick en knoppen) en stuurt de data via MQTT (Mosquitto) naar Node-RED, waar foutieve metingen eruit gefilterd worden via een `function` node. Enkel geldige metingen worden opgeslagen in InfluxDB en getoond op een dashboard. De volledige stack wordt beheerd met Portainer en automatisch gedeployed via GitHub Actions naar een self-hosted runner.

---

## 1. Architectuur & Datastroom

```text
Sensor simulator (Python) -> Mosquitto (MQTT broker) -> Node-RED -> InfluxDB
```

Alle containers draaien in een eigen geïsoleerd Docker-netwerk (`gateway_net`) en worden beheerd via **Portainer**.

| Service | Rol | Poort | Volume |
| :--- | :--- | :--- | :--- |
| **`sensor-simulator`** | Python-script dat gamepad-data genereert en publiceert via MQTT | Intern (`gateway_net`) | — |
| **`mosquitto`** | Lokale MQTT-broker (`eclipse-mosquitto:2`) | `1883:1883` | `mosquitto_data` |
| **`nodered`** | Leest MQTT in, valideert/filtert via een `function` node en stuurt naar InfluxDB | `1880:1880` (`http://localhost:1880`) | `nodered_data` |
| **`influxdb`** | Tijdreeksdatabank (`sensordata`) en dashboard | `8086:8086` (`http://localhost:8086`) | `influxdb_data` |
| **`portainer`** | Webbeheer van alle Docker-containers, netwerken en volumes | `9443:9443` (`https://localhost:9443`) | `portainer_data` |

---

## 2. Gebruikte tools & projectstructuur

* **Containerisatie:** Docker & Docker Compose
* **Sensor-simulator:** Python 3.11 (`paho-mqtt<2.0.0`)
* **MQTT-broker:** Eclipse Mosquitto 2
* **Dataverwerking:** Node-RED
* **Database & dashboard:** InfluxDB (`sensordata`)
* **Beheer:** Portainer (`portainer/portainer-ce:latest`)
* **CI/CD & versiebeheer:** Git & GitHub Actions (self-hosted runner)
* **Virtualisatie (opgezet op tweede laptop):** Hyper-V & Proxmox VE 9.3.1

```text
smart-sensor-gateway/
├── .github/workflows/ci-cd.yml   # GitHub Actions CI/CD-pipeline
├── mosquitto/config/
│   └── mosquitto.conf            # Configuratie van Mosquitto
├── nodered/
│   └── flows.json                # Geëxporteerde Node-RED flow (met function node)
├── sensor-simulator/
│   ├── Dockerfile                # Image build voor de Python-simulator
│   ├── requirements.txt          # Python-afhankelijkheden
│   └── sensor.py                 # Datageneratie & MQTT-publisher
├── img/                          # Screenshots van de werkende omgeving
├── .env.example                  # Voorbeeldbestand voor omgevingsvariabelen
├── .gitignore                    # Sluit .env en lokale bestanden uit van Git
├── docker-compose.yml            # Orchestratie van alle 5 containers
├── README.md                     # Technische documentatie
└── REFLECTIE.md                  # Reflectie en taakverdeling
```

---

## 3. Werking van de onderdelen

* **MQTT-communicatie:** `sensor.py` publiceert metingen naar twee topics op de lokale Mosquitto-broker:
  * `gamepad/joystick/xy` — X/Y-waarden van de joystick
  * `gamepad/buttons/status` — status van de knoppen
* **Node-RED dataverwerking (`nodered/flows.json`):**
  * De flow leest beide MQTT-topics in en verwerkt elk bericht via een zelfgeschreven **`function` node (`function 1`)**.
  * De JSON-payload wordt geparsed en gevalideerd zodat foute of onrealistische metingen worden weggefilterd en enkel correcte data doorgaat naar InfluxDB.
* **InfluxDB & dashboard:**
  * Geldige metingen worden opgeslagen in de bucket **`sensordata`**.
  * Het dashboard bevat een **live weergave** van de joystick- en knopwaarden en **gemiddelden over 1 uur en 24 uur**.

---

## 4. Lokaal installeren en starten

1. Clone de repository en open de projectmap:
   ```bash
   git clone [https://github.com/msab131/smart-sensor-gateway.git](https://github.com/msab131/smart-sensor-gateway.git)
   cd smart-sensor-gateway
   ```
2. Maak een `.env`-bestand op basis van `.env.example` en vul je eigen InfluxDB-gegevens in:
   ```powershell
   Copy-Item .env.example .env
   ```
   *(Linux/macOS: `cp .env.example .env`)*
3. Start de volledige stack:
   ```bash
   docker compose up -d --build
   docker compose ps
   ```
4. Open de webinterfaces:
   * **Node-RED:** `http://localhost:1880` *(importeer indien nodig `nodered/flows.json`)*
   * **InfluxDB:** `http://localhost:8086`
   * **Portainer:** `https://localhost:9443` *(accepteer de zelfondertekende certificaatwaarschuwing)*

---

## 5. CI/CD-pipeline & Virtualisatie-omgeving

### Proxmox-omgeving & keuze van self-hosted runner
* Op een tweede Windows-laptop werd **Proxmox VE 9.3.1** opgezet binnen **Hyper-V** met nested virtualization actief (`/dev/kvm` beschikbaar, CPU-flags = `8`).
* Netwerkconfiguratie in Proxmox: uplink-bridge **`vmbr0`** (Hyper-V Default Switch) en interne NAT-bridge **`vmbr1`** (`10.10.10.1/24`, `ip_forward = 1` en `iptables MASQUERADE`).
* **VM 100 (`unbuntu-runner`)** werd aangemaakt (2 vCPU's type `host`, 4 GiB RAM, 32 GiB schijf, gekoppeld aan `vmbr1`) en de installatie van **Ubuntu 26.04.1 LTS** werd gestart.
* Wegens tijdgebrek op de tragere tweede laptop is de Ubuntu-installatie niet afgerond. Om de CI/CD-pipeline toch volledig end-to-end werkend te testen, is de **self-hosted GitHub Actions runner** (`mateo`, labels `self-hosted`, `Windows`, `X64`) op de Windows-host met Docker Desktop gekoppeld en gestart via `./run.cmd`.

### Automatische workflow (`.github/workflows/ci-cd.yml`)
Er is **geen inkomende verbinding van GitHub naar de runner nodig** — de runner pollt zelf uitgaand naar GitHub. De pipeline bestaat uit twee jobs:

1. **`build-and-test` (GitHub-hosted runner):**
   * Controleert de Python-code met `flake8`.
   * Valideert de Compose-configuratie met `docker compose config -q`.
   * Test de Docker-build met `docker build -t sensor-sim:test ./sensor-simulator`.
   * Fouten tijdens build of linting zijn direct zichtbaar in het tabblad **Actions**.
2. **`deploy` (self-hosted runner):**
   * Draait automatisch na een geslaagde `build-and-test` bij een `push` naar `main`.
   * Haalt de nieuwste code op via `actions/checkout@v4`.
   * Genereert `.env` veilig vanuit **GitHub Repository Secrets** (`INFLUX_USERNAME`, `INFLUX_PASSWORD`, `INFLUX_ORG`, `INFLUX_BUCKET`, `INFLUX_TOKEN`) via PowerShell.
   * Stopt/vervangt oude containers en start de nieuwe stack automatisch zonder manuele tussenkomst:
     ```bash
     docker compose -p smart-sensor-gateway down --remove-orphans
     docker compose -p smart-sensor-gateway up -d --build
     docker compose -p smart-sensor-gateway ps
     ```

---

## 6. Bonusuitbreidingen

* **Bonus 1 — Beveiliging (Secrets Management & Netwerkisolatie):**
  * Credentials en InfluxDB-tokens staan nooit in Git: `.env` wordt genegeerd via `.gitignore`, lokaal gedocumenteerd via `.env.example` en in CI/CD veilig geïnjecteerd via **GitHub Repository Secrets**.
  * Alle containers communiceren binnen een afgescheiden Docker-bridge (`gateway_net`). In Proxmox is bovendien een aparte NAT-bridge (`vmbr1`) gebruikt zodat geen poorten rechtstreeks naar het internet openstaan.
  * Dankzij de uitgaande verbinding van de self-hosted runner (pull-principe) zijn er geen inkomende firewallregels of publieke SSH-poorten nodig voor automatische deployments.
* **Bonus 2 — Geautomatiseerde codekwaliteit & buildvalidatie:**
  * Elke push/PR doorloopt eerst **`flake8`**, **`docker compose config -q`** en een geïsoleerde Docker-testbuild vóór de deployment start. Zo worden fouten opgevangen voordat ze de draaiende stack raken.

---

## 7. Screenshots

### Node-RED flow (met `function` node)
![Node-RED flow](img/nodeRed.png)

### InfluxDB dashboard
![InfluxDB dashboard](img/InfluxDB.png)

### Portainer containeroverzicht
![Portainer](img/Portainer.png)
---

## 8. Reflectie

Zie [REFLECTIE.md](REFLECTIE.md) voor de volledige reflectie en taakverdeling.
