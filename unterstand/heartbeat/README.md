# Heartbeat (`unterstand-heartbeat`)

## Zweck
Beweist lückenlos, **wann** der Pi zuletzt gelebt hat. Sendet alle 5 min
boot_id + uptime an eine HA-Webhook-Automation (`automation.unterstand_herzschlag`,
Logbook-Eintrag). Zusammenspiel mit dem Watchdog-Petter:

| Heartbeat-Bild in HA | Bedeutung |
|---|---|
| Lücke ≤ ~16 min, dann neue boot_id | Watchdog hat gerettet (Reset) |
| Lücke ohne neue boot_id danach | Strom weg / HW-Defekt / WLAN-Ausfall von aussen |
| durchlaufend | alles gut |

## History
Ursprünglich als cron installiert — stellte sich am 12.12.2026 als **nie aktiv**
heraus (leere Crontab, Script lag nur auf dem Gerät). Deshalb: systemd-Timer
(bootfest, Status sichtbar über `systemctl list-timers`).

## Deployment
1. `heartbeat.sh` → `/home/pi/heartbeat.sh` (chmod 755, gehört pi)
2. Secret-Datei: `sudo cp heartbeat.example /etc/default/unterstand-heartbeat` und
   echte Webhook-ID eintragen (HA → Einstellungen → Automatisierungen →
   `unterstand_herzschlag` → Webhook-ID)
3. Units → `/etc/systemd/system/`, dann
   `sudo systemctl daemon-reload && sudo systemctl enable --now unterstand-heartbeat.timer`
4. Test: `systemctl start unterstand-heartbeat.service` → HA-Logbook der Automation
