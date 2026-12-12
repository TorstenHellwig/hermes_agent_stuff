# Smart Watchdog-Petter (`unterstand-wdt`)

## Problem
Der Pi Zero 2 W im Unterstand fror mehrfach täglich ein (WLAN/SDIO-Stack, Kernel
6.6.51). Der systemd-`RuntimeWatchdogSec=1800` rettete nicht:

1. **BCM2835-Hardware-Limit:** der Pi-Watchdog kann maximal ~15 s Timeout.
   systemd meldet „30 min", füttert intern aber nach dem realen (kurzen) Timeout —
   und solange systemd selbst lebt (bei Teil-Freezes tut es das), wird ohnehin
   weitergefüttert. Nebenbefund: `daemon-reexec` schliesst das Device ohne
   Magic-Close → Reset nach ≤15 s (live beobachtet).
2. systemd-Pettern erkennt nur „PID1 hängt", nicht „Netzwerk/Dateisystem tot".

## Design
`unterstand-wdt.py` hält `/dev/watchdog0` **exklusiv** (bcm2835 ist Single-Open —
systemd-Laufzeitwatchdog muss aus sein, sonst EBUSY) und füttert alle `WDT_INTERVAL`
(5 s) nur wenn beide Bedingungen gelten:

* Netzwerk: Ping auf Gateway **oder** Home Assistant **oder** 1.1.1.1 (einer reicht)
* Dateisystem: echter `open+fsync`-Schreibtest auf der Root-Partition

Bei Ausfall: `WDT_GRACE` (900 s) Toleranz mit weiterfüttern (Router-Update ≠ Tod),
danach Fütter-Stopp → Hardware-Reset in ≤15 s.

Nebenfunktion Selbstheilung: antwortet der mediamtx-HLS-Check 3× in Folge nicht,
startet nur **mediamtx** neu (nicht der Pi).

Magic-Close (`V`) bei SIGTERM → kein Reset bei normalem Dienst-Stopp/Shutdown.

## Grenzen / Hinweise
* Bei sehr langem Shutdown (>15 s nach Dienst-Stopp ohne Magic-Close-Pfad) kann
  ein Reset nachlegen — gefahrlos (ext4-journal), aber beim Debuggen wissen.
* Testhook: `touch /tmp/wdt-test-fail` simuliert Netzwerk-Tod (tmpfs → bootfest).
* Reset ist stromlos-artig: journald/ext4-journal verkraften das, normale
  Shutdowns bleiben sauber.

## Test (12.12.2026, live)
`WDT_GRACE=20` + Testflag gesetzt → „Fuettern EINGESTELLT" im Journal → harter
Reset ~16 s später → neue Boot-ID, alle Dienste aktiv. Grace danach zurück auf 900.

## Deployment
`install.sh` (idempotent, von der Arbeitsstation per SSH, Root-Rechte nötig):
legt Backup an, installiert Skript/Unit/Env, deaktiviert systemd-Laufzeitwatchdog,
startet den Petter und verifiziert ihn.

```
./install.sh pi@unterstand.home
```
