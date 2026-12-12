# mediamtx auf dem Unterstand-Pi

Single-File-Installation: `/home/pi/mediamtx` + `/home/pi/mediamtx.yml`
(systemd-Dienst `mediamtx.service`). Kamera-Path `cam` mit `source: rpiCamera`
(1280×960, 2 Mbit), HLS/RTSP/WebRTC auf Standardports.

## Status
* v1.22.1 seit 12.12.2026 (zuvor v1.11.3 — das alte Binary warf nach einem
  Kernel-/rpicam-Update `VIDIOC_QBUF`-Encoderfehler, Update war überfällig).
* v1.22.1 akzeptiert die 1.11er Config; nur zwei Deprecation-Warnungen:
  `rpiCameraProfile` → `rpiCameraHardwareH264Profile`,
  `rpiCameraLevel` → `rpiCameraHardwareH264Level`.

## Update
`./update-mediamtx.sh pi@unterstand.home <tarball>` — sicheres Verfahren mit
Backup vor Tausch (siehe Kommentar im Skript zum `tar`-Pitfall). Rollback: die
je Version abgelegten `~/mediamtx.v<alt>.bak` zurückbenennen.

## Hänger-Frühwarnung
Der Watchdog-Petter (../watchdog) startet mediamtx automatisch neu, wenn der
HLS-Check 3× (≈ 90 s) nicht antwortet — Stream-Hänger heilen also ohne Pi-Reboot.

## Hinweis ov5647
`ov5647 ... i2c read error / probe failed (-5)` direkt nach dem Boot ist ein
bekanntes, harmloses Boot-Race; massgeblich ist, dass mediamtx die Cam danach
sieht (`curl http://<pi>:8888/cam/` → 200).
