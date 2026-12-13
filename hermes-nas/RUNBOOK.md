# Hermes-Agent-Umzug: Mint-PC → speicher.home (Plan B)

**Warum:** Der home-assistant-Agent soll permanent laufen und auf HA-Events
reagieren, auch wenn der Arbeits-PC aus ist. Er läuft bewusst NICHT auf dem
HA-Host (Add-on wäre Plan A), damit Agent und HA nicht gemeinsam sterben.
Model (MLX) und Hindsight bleiben auf macstudio.home, nur der Gateway zieht um.

**Bauplan:** offizielles Docker-Image `nousresearch/hermes-agent`,
Data-Volume `/opt/data`, Gateway s6-supervisiert, kein publizierter Port.

## Verzeichnislayout auf dem NAS

```
/srv/<pool>/docker/hermes/
├── compose.yaml          # aus diesem Repo (hermes-nas/)
├── .env                  # API_SERVER_KEY (chmod 600, nicht ins Repo)
├── hermes-data/          # → /opt/data  (IST das home-assistant-Profil, flach)
│   ├── .env config.yaml SOUL.md ...
│   └── work/             # → /root/Dev (smarthome-ops-Clone)
├── ssh/                  # → /root/.ssh (Deploy-Key + Pi-Key + known_hosts)
└── exchange/             # → /root/hermes_exchange (Dateiaustausch)
```

`hermes-data/` ist das einzige Datengut — muss in den Duplicati-Job.

## 1. Vorbereitung (NAS, einmalig)

```bash
mkdir -p /srv/<pool>/docker/hermes/{hermes-data,ssh,work,exchange}
cd /srv/<pool>/docker/hermes
# Repo-Inhalt hermes-nas/ -> compose.yaml hierher kopieren (oder Repo klonen)
cp .env.example .env && chmod 600 .env
# API_SERVER_KEY=$(openssl rand -hex 32) in .env eintragen
# SSH: nur die Betriebs-Keys, NICHT private Alltags-Keys:
cp ~/.ssh/id_ed25519_github_smarthome* ~/.ssh/hermes_unterstand_ed25519* ~/.ssh/known_hosts ssh/
chmod 600 ssh/id_ed25519_github_smarthome ssh/hermes_unterstand_ed25519
git clone git@github.com:TorstenHellwig/hermes_agent_stuff.git work/smarthome-ops
```

## 2. Profil packen (Mint-PC)

```bash
# HERMES_HOME des PCs: /home/th13/.hermes/profiles/home-assistant
tar czf /tmp/hh-profile.tar.gz --exclude=cache --exclude='*.jsonl.gz' \
    -C /home/th13/.hermes/profiles home-assistant
scp /tmp/hh-profile.tar.gz th13@speicher.home:/tmp/
```

(`--exclude=cache` spared ~60 MB Cache-Müll; Transkripte bleiben erhalten.)

## 3. Erster Start — TORTELPUNKT 1: Gateway läuft noch NICHT parallel!

Auf dem NAS:

```bash
cd /srv/<pool>/docker/hermes
# Flach entpacken (--strip-components=1): /opt/data IST das Profil.
# Ein Profil unter profiles/ bekommt in aktuellen Hermes-Versionen keinen
# eigenen Gateway mehr; Notnagel wäre gateway.standalone: true im Profil —
# nur ein Übergangs-Shim, nicht für Dauerbetrieb.
tar xzf /tmp/hh-profile.tar.gz --strip-components=1 -C hermes-data/
docker compose up -d
docker compose logs -f hermes     # Gateway-Start abwarten (~30-90 s)
docker compose ps                 # STATUS (healthy) anstreben
docker exec hermes-ha hermes --version
docker exec hermes-ha hermes gateway status
```

**Erst danach** auf dem PC den lokalen Gateway stoppen (Desktop-App: Gateway
beenden bzw. `hermes gateway stop`), damit der Telegram-Bot nie doppelt
connected ist. Dann Telegram-Test: kurze Frage an den Bot → Antwort muss vom
NAS kommen (`docker compose logs` zeigt den eingehenden Update-Traffic).

Falls der PC-Gateway nicht rechtzeitig aufhörte: Telegram-Antworten kommen
alternierend von zwei Instanzen → sofort PC-Gateway stoppen, nichts kaputt.

## 4. Funktions-Check nach dem Cut

> Falls `docker compose ps` „unhealthy" zeigt, der Gateway aber laut
> `hermes gateway status` läuft: nur der healthcheck-Pfad passt dann nicht —
> im Container `curl -s http://127.0.0.1:8642/health` testen und den Pfad in
> compose.yaml korrigieren. Der Gateway selbst hängt nicht am healthcheck.

- [ ] Telegram-Roundtrip (Antwort aus NAS-Log sichtbar)
- [ ] Event-Reaktion: Test-Sensor in HA ändern → Adapter meldet sich
- [ ] `docker exec hermes-ha curl -s http://192.168.1.200:8123/api/` → `{"message":"API running."}`
- [ ] Hindsight: `docker exec hermes-ha curl -s http://192.168.1.227:8888/health` (bzw. Memory-Testfrage in Telegram)
- [ ] Pi-SSH: `docker exec hermes-ha ssh -o BatchMode=yes pi@unterstand.home true && echo OK`
- [ ] Git-Push: `docker exec hermes-ha git -C /root/Dev/smarthome-ops push --dry-run`

## 5. Update-Pfad

```bash
cd /srv/<pool>/docker/hermes
docker compose pull && docker compose up -d   # image: stable
```
Vorher Digest notieren (Rollback-Anker):
`docker image inspect nousresearch/hermes-agent:stable --format '{{index .RepoDigests 0}}'`

## 6. Rollback (jederzeit)

```bash
docker compose down                            # NAS-Gateway aus
# PC: Desktop-App/Gateway wieder starten -> alter Stand übernimmt,
# Profil auf dem PC ist beim Umzug nie verändert worden (nur kopiert!).
```
Nach einem Rollback bleibt das NAS-Profil als Stand-by-Kopie erhalten;
beim nächsten Migrationsversuch von vorn mit frischem Tar vom PC.

## 7. Backups

Duplicati-Job auf dem NAS muss `hermes-data/` einschließen (entspricht dem
früheren ~/.hermes-Wert des PCs). Grösse nach Umzug: ~115 MB.

## Hinweise / bekannte Endpunkte

- mDNS (.local) gibt es im Container nicht → `extra_hosts` in compose.yaml
  pflegen, wenn sich IPs von HA/Mac/Pi je ändern.
- Der Desktop-App-Chat zum NAS-Agenten geht optional über das Remote-Backend
  (Doku: „Connecting to a remote backend“); Telegram funktioniert ohne alles.
- Kein Port publiziert; health nur im Container-Netz. Monitoring-Idee wie bei
  der Pi-Herzschlag-Automation: HA-automation prüft per REST, ob der Agent
  lebt (z. B. alle 15 min against `http://speicher.home:PORT`, falls je ein
  health-Port veröffentlicht wird) — aktuell genügt: keine Telegram-Antwort = tot.
