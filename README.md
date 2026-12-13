# smarthome-ops

Betriebs-Wissen und selbstgebaute Lösungen für Torstens Smart Home
(Home Assistant, Raspberry-Pi-Aussenstationen, Netzwerk-Eigenbau).

Enthält Skripte, systemd-Units und Installations-/Deploy-Anleitungen zu allen
Lösungen, die im laufenden Betrieb entstanden sind — damit nichts im Kopf
oder auf einem Gerät allein verloren geht.

## Struktur

| Verzeichnis | Inhalt |
|---|---|
| `unterstand/` | Kamera-Pi `unterstand.home` (RPi Zero 2 W, mediamtx): Watchdog-Petter, Heartbeat, Update-Prozeduren |
| `homeassistant/` | Sicherheitskopien der HA-Konfiguration: UI-Automationen (Export) und YAML-Pakete |
| `hermes-nas/` | Hermes-Agent (home-assistant-Profil) als Docker-Gateway auf `speicher.home`: compose-Datei, Migrations-Runbook, Update-/Rollback-Pfad |

Zukünftige Lösungen: ein Verzeichnis pro Host/Funktionsbereich, pro Lösung ein
Unterordner mit `<name>.service`, Config-Datei, README (Warum + Design + Test)
und ggf. `install.sh`.

## Grundregeln

1. **KEINE Secrets ins Repo.** Webhook-IDs, Tokens, Passwörter gehören auf die
   Geräte (z. B. `/etc/default/<name>`) und hier nur als `<PLATZHALTER>` in
   `.example`-Dateien.
2. Jede Lösung hat ein README mit: Problem, Design, Hardware-Grenzen,
   Testnachweis, Deployment- und Rollback-Weg.
3. `install.sh` ist idempotent und legt vor Änderungen Backups an.
4. Änderungen an produktiven Geräten nur nach Rücksprache (HA sowieso nur lesend
   ohne Freigabe).
