# API Composition Demo

Deze demo laat twee manieren zien om een samengesteld **student dashboard** aan te bieden via **Kong Gateway**:

1. **Kong-only** – de compositielogica zit in Kong zelf.
2. **Kong + BFF** – Kong routeert naar een aparte BFF-service die het dashboard assembleert.

Beide varianten gebruiken dezelfde basisservices:

- `profile`
- `grades`
- `schedule`
- `alerts`

Naast deze basisservices is er een demo1 scenario: `simple-profile-demo`. Hierin wordt alleen de eenvoudige transformatie en verrijking getoond.

Verder is er nog het ingewikkelde scenario: `student-dashboard`, die we in demo2 gebruiken om de variant met en de variant zonder BFF te demonstreren.

Daarnaast is er een eenvoudige web-UI waarmee je de scenario’s kunt testen.

---

## Projectstructuur

```text
KONG-DEMO/
  api-composition-demo/
    bff/
      app.py
      Dockerfile
      requirements.txt
    kong/
      plugins/
        student_dashboard.lua
      kong-kong-only.yml
      kong-with-bff.yml
      kong.yml
    scripts/
      up-ui.sh
      up-kong-only.sh
      up-with-bff.sh
      down-all.sh
    ui/
      ui.py
      requirements.txt
    docker-compose.yml
    docker-compose.kong-only.yml
    docker-compose.with-bff.yml
    docker-compose.ui.yml
    README.md
  shared/
    services/
      Dockerfile
      requirements.txt
      service.py
```

## Wat doet elke map?

- `shared/` bevat de herbruikbare backendservices.
- `api-composition-demo/kong/` bevat de declaratieve Kong-configuraties voor beide varianten.
- `api-composition-demo/bff/` bevat de aparte BFF-service voor de variant **Kong + BFF**.
- `api-composition-demo/ui/` bevat de Gradio-UI.
- `api-composition-demo/scripts/` bevat startscripts.

---

## Vereisten

Zorg dat dit lokaal beschikbaar is:

- Docker Desktop of Docker Engine
- Docker Compose v2 (`docker compose`)
- Bash shell (Git Bash, WSL of macOS/Linux shell)

Controleer bijvoorbeeld:

```bash
docker --version
docker compose version
```

---

## Starten van de UI

Start eerst alleen de UI:

```bash
./scripts/up-ui.sh
```

Open daarna in je browser (LET OP: dit kan 30 seconden duren):

```text
http://localhost:7860
```

De UI blijft hetzelfde voor beide demo-varianten. Je hoeft de UI dus niet opnieuw te starten als je van variant wisselt.

---

## Starten van de demo-varianten

### Variant 1 – Kong-only

```bash
./scripts/up-kong-only.sh
```

Deze variant laat zien dat het dashboard via Kong wordt aangeboden zonder aparte BFF-service.

### Variant 2 – Kong + BFF

```bash
./scripts/up-with-bff.sh
```

Deze variant laat zien dat Kong het dashboard-routepunt publiceert, maar dat de echte assemblage in de BFF plaatsvindt. De eenvoudige routes gaan overigens niet via de BFF.

---

## Kong Manager openen

Open Kong Manager in je browser, als je wilt laten zien hoe deze is geconfigureerd.

- `http://localhost:8002`

## Variant wisselen

Je kunt wisselen zonder de UI te stoppen:

1. laat de UI draaien
2. start de gewenste variant met het juiste script

Bij het wisselen is er heel even een moment waarop Kong opnieuw opstart. In die paar seconden kan de UI tijdelijk een timeout geven. Probeer de request dan na een paar seconden opnieuw.

---

## Alles stoppen

```bash
./scripts/down-all.sh
```

Dit stopt de UI en de demo-containers.

---

## Handmatig starten zonder scripts

Als je liever direct met Docker Compose werkt:

### UI

```bash
docker network create api-demo-net || true
docker compose -f docker-compose.ui.yml up --build -d
```

### Kong-only

```bash
docker network create api-demo-net || true
docker compose -f docker-compose.yml -f docker-compose.kong-only.yml up --build -d
```

### Kong + BFF

```bash
docker network create api-demo-net || true
docker compose -f docker-compose.yml -f docker-compose.with-bff.yml up --build -d
```

---

## Scenario’s in de UI

De UI biedt normaal gesproken deze scenario’s:

- `Profile via Kong`
- `Simple-profile via Kong`
- `Grades via Kong`
- `Schedule via Kong`
- `Alerts via Kong`
- `Student dashboard via Kong-only of via Kong en BFF (afhankelijk van de backend)`

Daarmee kun je zowel eenvoudige service-calls als het samengestelde dashboard demonstreren.

---

## Belangrijkste routes

### Basisservices via Kong

- `GET /profile`
- `GET /grades`
- `GET /schedule`
- `GET /alerts`

Deze routes gaan alleen door Kong, zonder BFF.

### Simple profile via Kong

- `GET /simple/profile`

Deze route gaat alleen door Kong, zonder BFF.

### Dashboard via Kong

- `GET /complex-kong/student-dashboard`

Deze dashboard-route is in beide varianten gelijk. Het verschil zit in de implementatie achter Kong. Er is een route met een BFF en zonder BFF.

---

## Wat is het verschil tussen de twee varianten?

### Kong-only

In deze variant zit de dashboardlogica in Kong zelf, bijvoorbeeld via declaratieve config en Lua/plugin-logica in de map `kong/plugins/`.

Bestanden:

- `kong/kong-kong-only.yml`
- `kong/plugins/student_dashboard.lua`

### Kong + BFF

In deze variant routeert Kong het dashboard-endpoint door naar de BFF-service.

Bestanden:

- `kong/kong-with-bff.yml`
- `bff/app.py`

De BFF haalt gegevens op bij `profile`, `grades`, `schedule` en `alerts` en bouwt daar één dashboardresponse van.

---

## Health en controles

### UI openen

```text
http://localhost:7860
```

### Kong direct testen

```bash
curl http://localhost:8000/profile
curl http://localhost:8000/simple/profile
curl http://localhost:8000/grades
curl http://localhost:8000/schedule
curl http://localhost:8000/alerts
curl http://localhost:8000/complex-kong/student-dashboard
```

### Draaiende containers controleren

```bash
docker ps
```

### Logs bekijken

```bash
docker logs kong
docker logs demo-ui
```

Voor de BFF-variant kun je ook de BFF-logs bekijken:

```bash
docker logs <bff-container-naam>
```

---

## Veelvoorkomende problemen

### De UI opent niet

Controleer of de UI-container draait:

```bash
docker ps
```

En bekijk de logs:

```bash
docker logs demo-ui
```

### Timeout in de UI

Dat betekent meestal dat:

- Kong nog niet klaar is met starten
- een backendservice nog niet klaar is
- of dat je net tussen twee varianten aan het wisselen bent

Wacht een paar seconden en probeer opnieuw.

### Dashboard werkt niet, maar basisservices wel

Dan zit het probleem meestal in de dashboard-compositie:

- in de Kong-only variant in de Kong/Lua-config
- in de Kong+BFF variant in de BFF-service of de onderliggende service-calls

---

## Samenvatting

Deze demo ondersteunt twee architectuurvarianten met één gedeelde UI:

- **Kong-only**
- **Kong + BFF**

Start de UI één keer, wissel daarna tussen de varianten, en gebruik dezelfde frontend om de verschillen te demonstreren.
