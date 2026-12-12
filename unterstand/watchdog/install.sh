#!/usr/bin/env bash
# Deployment des schlauen Watchdog-Petters. Idempotent.
# Aufruf: ./install.sh pi@unterstand.home
set -euo pipefail
HOST="${1:?Usage: install.sh user@host}"
cd "$(dirname "$0")"
SSH="ssh -o BatchMode=yes -o ConnectTimeout=8 $HOST"

scp -o BatchMode=yes unterstand-wdt.py "$HOST:/tmp/unterstand-wdt.py.new"
$SSH 'python3 -m py_compile /tmp/unterstand-wdt.py.new'

# 1) systemd-Laufzeitwatchdog ausschalten (bcm2835 ist Single-Open)
$SSH 'if grep -qsE "^RuntimeWatchdogSec=[^#]" /etc/systemd/system.conf; then
        sudo sed -i "s/^RuntimeWatchdogSec=.*/#RuntimeWatchdogSec -- uebernimmt unterstand-wdt.service/" /etc/systemd/system.conf
        sudo systemctl daemon-reexec
      fi
      systemctl show -p RuntimeWatchdogUSec | grep -q "=0" || { echo "WARN: RuntimeWatchdogUSec nicht 0"; }'

# 2) Dateien installieren (Backup der Vorgängerversion)
$SSH 'test -f /usr/local/sbin/unterstand-wdt.py && sudo cp -a /usr/local/sbin/unterstand-wdt.py /usr/local/sbin/unterstand-wdt.py.bak || true
      sudo cp /tmp/unterstand-wdt.py.new /usr/local/sbin/unterstand-wdt.py && sudo sync'
scp -o BatchMode=yes unterstand-wdt.service "$HOST:/tmp/unterstand-wdt.service"
scp -o BatchMode=yes unterstand-wdt.env "$HOST:/tmp/unterstand-wdt.env"
$SSH 'sudo cp /tmp/unterstand-wdt.service /etc/systemd/system/unterstand-wdt.service
      # Env nur anlegen, nie blind überschreiben (Laufwerte bleiben erhalten)
      test -f /etc/default/unterstand-wdt || sudo cp /tmp/unterstand-wdt.env /etc/default/unterstand-wdt
      sudo systemctl daemon-reload
      sudo systemctl enable --now unterstand-wdt
      sudo systemctl restart unterstand-wdt'

# 3) Verifikation
sleep 6
$SSH 'systemctl is-active unterstand-wdt && journalctl -u unterstand-wdt -n 3 --no-pager | grep -E "Watchdog aktiv|OK"'
echo "OK: unterstand-wdt deployt auf $HOST"
