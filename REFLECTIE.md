# Reflectie & Taakverdeling — Smart Sensor Gateway

## Taakverdeling
Dit project werd **individueel** uitgevoerd door **Mateo Sabina Rodriguez**:
* Python sensor-simulator (`sensor.py`, `Dockerfile`, `requirements.txt`) en Mosquitto-configuratie (`mosquitto.conf`)
* Node-RED dataverwerking (`function` node voor validatie en filtering) en export van `flows.json`
* InfluxDB-opslag (`sensordata`) en dashboardconfiguratie (live waarden + 1u- en 24u-gemiddelden)
* Docker Compose-stack (`docker-compose.yml`, netwerk `gateway_net`, persistente volumes en Portainer)
* Hyper-V / Proxmox VE 9.3.1 opzet met NAT-netwerk (`vmbr1`) en VM 100 (`unbuntu-runner`)
* GitHub Actions CI/CD-pipeline (`ci-cd.yml`), self-hosted runner, secrets-beheer en documentatie

## Wat goed ging
* De volledige stack van vijf containers (Python simulator, Mosquitto, Node-RED, InfluxDB en Portainer) werkt reproduceerbaar samen via `docker-compose.yml` met relatieve paden en benoemde volumes.
* Door `build-and-test` en `deploy` te scheiden in GitHub Actions werden fouten vroeg opgevangen: `flake8` haalde meteen opmaakfouten en ontbrekende lege regels op het einde van een bestand uit `sensor.py` voordat er werd gedeployed.
* Het koppelen van de self-hosted runner met enkel uitgaande verbinding naar GitHub verliep vlot en toont het CI/CD-principe zonder poorten te moeten openzetten.

## Technische uitdagingen & oplossingen
* **Hyper-V, Proxmox en nested virtualization:** Om een extra VM binnen Proxmox op een Windows-laptop te kunnen draaien, moest nested virtualization worden geactiveerd zodat `/dev/kvm` beschikbaar was (8 CPU-flags). VM 100 kreeg daarna CPU-type `host`.
* **NAT-netwerk (`vmbr1`) in Proxmox:** Achter de Hyper-V Default Switch (`vmbr0`) werd een interne bridge `vmbr1` (`10.10.10.1/24`) ingesteld met `ip_forward = 1` en `iptables MASQUERADE`. Een dubbele definitie van `vmbr1` gaf een waarschuwing bij `ifreload -a`, maar de NAT-regels en routing werkten correct.
* **Tijdsdruk en wissel naar Windows self-hosted runner:** De grafische installatie van Ubuntu 26.04.1 LTS in Proxmox ging te traag op de tweede laptop. Om de automatische deployment toch volledig end-to-end te kunnen aantonen, is de self-hosted runner (`mateo`, `./run.cmd`) op de snelle Windows-pc met Docker Desktop gedraaid, waarbij de `.env`-generatie in `ci-cd.yml` is omgezet naar PowerShell-syntax.
* **Docker Desktop-daemon en lokale testen:** Tijdens het lokaal testen gaf `docker compose` eerst een `npipe`-verbindingsfout omdat Docker Desktop nog niet actief was. Na het opstarten van Docker Desktop draaiden alle vijf containers op `Up`.
* **Secrets & beveiliging:** `.env` mocht niet op GitHub terechtkomen. Daarom is `.env.example` toegevoegd voor lokaal gebruik en bouwt de `deploy`-job `.env` automatisch op vanuit GitHub Repository Secrets.

## Besluit
Met dit project is aangetoond hoe een industriële IoT-datastroom (MQTT -> Node-RED -> InfluxDB) samenwerkt met containerisatie, centraal beheer via Portainer en een geautomatiseerde CI/CD-pipeline met self-hosted runner zonder inkomende verbindingen van buitenaf.
