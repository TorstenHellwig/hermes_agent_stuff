# Host: `unterstand.home` — Raspberry Pi Zero 2 W (Aussenbereich)

| | |
|---|---|
| Rolle | Kamera-Stream (OV5647 → mediamtx: RTSP/HLS/WebRTC) |
| Adresse | 192.168.5.30 / `unterstand.home` (IoT-VLAN 192.168.5.0/24, per UniFi-Firewall kein Internet ausser DNS — für apt temporär freigeben) |
| SSH | Schlüssel-basiert (Schlüssel liegt auf der Arbeitsstation, nicht im Repo) |
| OS | Raspberry Pi OS bookworm armhf, Kernel 6.12.119+rpt (seit 12.12.2026; vorher 6.6.51) |
| Dienste | mediamtx, unterstand-heartbeat.timer, unterstand-wdt.service |

## Freeze-Historie
8.–12.12.2026: 6–7 spurlose Totaleinfrieren auf Kernel 6.6.51 (kein OOM, keine
Undervoltage-Spuren; Gerät verschwand aus der UniFi-Client-Liste).
Therapie: Kernel 6.12 (WLAN/SDIO-Fixes), mediamtx 1.22.1, plus
Watchdog-Petter + Heartbeat in diesem Ordner. Beobachtung läuft — das
Heartbeat-Logbook in HA (`automation.unterstand_herzschlag`) ist der Lackmustest.

## Lösch-/Änderungsreihenfolge, falls der Pi wieder hängt
1. Heartbeat-Lücke in HA prüfen (wann genau?)
2. Watchdog-Journal nach Reset suchen: `journalctl -u unterstand-wdt -b -1`
3. pingen → wenn tot: Watchdog-Petter sollte ≤ 16 min nach Netzverlust resettet
   haben; erst danach physisch stromlos.
