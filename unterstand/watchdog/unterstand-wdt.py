#!/usr/bin/env python3
"""unterstand-wdt: intelligenter Hardware-Watchdog-Petter fuer den Pi Zero 2 W.

Hardware-Realitaet: der BCM2835-Watchdog kennt max. ~15s Timeout. Deshalb:
  - solange das System gesund ist: alle WDT_INTERVAL s fuettern
  - bei krankhaftem Zustand erst WDT_GRACE s Toleranz (weiter fuettern, loggen),
    dann NICHT mehr fuettern -> Hardware-Reset innerhalb von <=15s

Gesundheit =
  Netzwerk: ping auf Gateway ODER Home Assistant ODER 1.1.1.1 (einer reicht)
    UND
  Dateisystem: echter fsync-Schreibtest auf der Root-Partition (mmcblk0p2)

Zusaetzliche Selbstheilung (unabhaengig vom Watchdog):
  antwortet mediamtx' HLS-Port 3x in Folge nicht, wird der Dienst neu gestartet.

Sauberer Stop (SIGTERM): Magic-Close 'V' -> Watchdog deaktivieren, kein Reset
bei normalem Shutdown. Treten Fehler auf, dass das nicht klappt, kann ein
Reset im Mittel der Shutdown-Pause folgen (bekannt, gefahrlos fuer ext4-journal).

Konfiguration /etc/default/unterstand-wdt:
  WDT_TIMEOUT=15    Hardware-Timeout (HW-Max ~15s)
  WDT_INTERVAL=5    Fuetter-/Pruefintervall (muß < TIMEOUT/2 sein)
  WDT_GRACE=900     Sekunden Toleranz bevor das Fuettern eingestellt wird
Testhook: /tmp/wdt-test-fail vorhanden => Netzwerkcheck liefert 'fehltgeschlagen'.
"""
import fcntl
import os
import signal
import struct
import subprocess
import sys
import time
import urllib.request

WDIOC_SETTIMEOUT = 0xC0045706  # _IOW('W', 6, int)
WDIOC_GETTIMEOUT = 0x80045707  # _IOR('W', 7, int)
WDIOC_KEEPALIVE  = 0xC0045705  # _IOW('W', 5, int)

WDT_DEV = "/dev/watchdog0"
ROOT_PROBE = "/wdt_probe.tmp"
TEST_FAIL_FLAG = "/tmp/wdt-test-fail"

TIMEOUT = int(os.environ.get("WDT_TIMEOUT", "15"))
INTERVAL = float(os.environ.get("WDT_INTERVAL", "5"))
GRACE = float(os.environ.get("WDT_GRACE", "900"))

PING_TARGETS = ["192.168.5.1", "192.168.1.200", "1.1.1.1"]
MEDIAMTX_URL = "http://127.0.0.1:8888/cam/"
MEDIAMTX_RESTART_AFTER = 3
# Mediamtx-Check nur alle N Daumenschlaege (HLS-HEAD ist guenstig, aber unnötig oft)
MEDIAMTX_CHECK_EVERY = 6


def log(msg):
    print(time.strftime("%Y-%m-%dT%H:%M:%S%z") + " " + msg, flush=True)


def ping_ok(target):
    try:
        r = subprocess.run(["/usr/bin/ping", "-c", "1", "-W", "1", target],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                           timeout=4)
        return r.returncode == 0
    except Exception:
        return False


def network_ok():
    if os.path.exists(TEST_FAIL_FLAG):
        return False
    return any(ping_ok(t) for t in PING_TARGETS)


def root_writable():
    try:
        with open(ROOT_PROBE, "w") as f:
            f.write(str(time.time()))
            f.flush()
            os.fsync(f.fileno())
        os.unlink(ROOT_PROBE)
        return True
    except Exception as e:
        log("root-Schreibtest FEHLER: %r" % (e,))
        return False


def stream_alive():
    try:
        req = urllib.request.Request(MEDIAMTX_URL, method="GET")
        with urllib.request.urlopen(req, timeout=5) as r:
            return 200 <= r.status < 400
    except Exception:
        return False


def restart_mediamtx():
    log("mediamtx-Stream tot -> systemctl restart mediamtx")
    try:
        subprocess.run(["/usr/bin/systemctl", "restart", "mediamtx"], timeout=60)
    except Exception as e:
        log("mediamtx-Restart fehlgeschlagen: %r" % (e,))


def main():
    global INTERVAL
    fd = None

    def graceful(signum, frame):
        log("Signal %d — Magic-Close, Petter beendet sauber" % signum)
        try:
            if fd is not None:
                os.write(fd, b"V")
                os.close(fd)
        except OSError:
            pass
        sys.exit(0)

    signal.signal(signal.SIGTERM, graceful)
    signal.signal(signal.SIGINT, graceful)

    fd = os.open(WDT_DEV, os.O_WRONLY | os.O_CLOEXEC)
    try:
        try:
            fcntl.ioctl(fd, WDIOC_SETTIMEOUT, struct.pack("i", TIMEOUT))
        except OSError as e:
            log("SETTIMEOUT(%d) abgelehnt (%r) — nutze bestehenden Timeout" % (TIMEOUT, e))
        try:
            real = struct.unpack("i", fcntl.ioctl(fd, WDIOC_GETTIMEOUT, struct.pack("i", 0)))[0]
        except OSError:
            real = TIMEOUT
        if real and real > 0 and INTERVAL >= real / 2.0:
            INTERVAL = max(2.0, real / 3.0)
            log("Intervall auf %.1fs reduziert (Timeout %ds)" % (INTERVAL, real))
        log("Watchdog aktiv: Timeout %ss, Intervall %.1fs, Grace %.0fs" % (real, INTERVAL, GRACE))
    except Exception as e:
        log("INIT-FEHLER: %r" % (e,))
        try:
            os.close(fd)
        except OSError:
            pass
        sys.exit(1)

    def feed():
        try:
            fcntl.ioctl(fd, WDIOC_KEEPALIVE, struct.pack("i", 0))
        except OSError:
            try:
                os.write(fd, b"\0")
            except OSError:
                pass

    feed()  # sofort, nicht erst nach Intervall
    first_bad = None
    stream_fail = 0
    tick = 0
    last_healthy_log = 0.0
    while True:
        tick += 1
        n_ok = network_ok()
        f_ok = root_writable()
        healthy = n_ok and f_ok

        if healthy:
            if first_bad is not None:
                log("System wieder gesund nach %.0fs — weiter gefuettert" % (time.monotonic() - first_bad))
                first_bad = None
            feed()
            now = time.time()
            if now - last_healthy_log > 3600:
                log("OK — alle Checks gruen")
                last_healthy_log = now
        else:
            if first_bad is None:
                first_bad = time.monotonic()
                log("Check FEHLGESCHLAGEN (net=%s fs=%s) — Grace %.0fs startet" % (n_ok, f_ok, GRACE))
            bad_dur = time.monotonic() - first_bad
            if bad_dur < GRACE:
                feed()  # Toleranz: Netz-Stoereroberungen nicht toetlich
                if int(bad_dur) % 60 < INTERVAL:
                    log("krank seit %.0fs (net=%s fs=%s), fuettere noch (Grace)" % (bad_dur, n_ok, f_ok))
            else:
                log("KRANK seit %.0fs > Grace — Fuettern EINGESTELLT, Reset folgt <= %ss" % (bad_dur, TIMEOUT))

        if tick % MEDIAMTX_CHECK_EVERY == 0:
            if stream_alive():
                stream_fail = 0
            else:
                stream_fail += 1
                log("mediamtx-Stream weg (%d/%d)" % (stream_fail, MEDIAMTX_RESTART_AFTER))
                if stream_fail >= MEDIAMTX_RESTART_AFTER:
                    restart_mediamtx()
                    stream_fail = 0

        time.sleep(INTERVAL)


if __name__ == "__main__":
    main()
