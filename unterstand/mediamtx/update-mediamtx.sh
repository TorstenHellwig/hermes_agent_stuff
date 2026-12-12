#!/usr/bin/env bash
# Sicheres Update des Single-File mediamtx-Binaries (RPi Zero 2 W).
# PITFALL, den dieses Skript verhindert: `tar xzf` im Zielverzeichnis
# ueberschreibt das laufende Binary, ein Backup ist danach weg.
# Aufruf: ./update-mediamtx.sh pi@unterstand.home /pfad/zu/mediamtx_vX_linux_armv7.tar.gz [dev]
set -euo pipefail
HOST="${1:?Usage: update-mediamtx.sh user@host tarball [dev]}"
TARBALL="${2:?Tarball fehlt (von https://github.com/bluenviron/mediamtx/releases)}"
DEV="${3:-armv7}"
SSH="ssh -o BatchMode=yes -o ConnectTimeout=8 $HOST"
BIN=/home/pi/mediamtx
[ -f "$TARBALL" ] || { echo "Tarball nicht gefunden: $TARBALL"; exit 1; }
uname -m >/dev/null; tar tzf "$TARBALL" mediamtx >/dev/null || { echo "kein mediamtx-Eintrag im Tarball"; exit 1; }

scp -o BatchMode=yes "$TARBALL" "$HOST:/home/pi/$(basename "$TARBALL")"
$SSH "set -e; cd /home/pi
      NEU=\$(mktemp -d)
      tar xzf $(basename "$TARBALL") -C \$NEU mediamtx
      test -x \$NEU/mediamtx
      ALT=\$($BIN --version | tr -d v)
      cp -a $BIN \$HOME/mediamtx.v\${ALT}.bak
      cp -a $BIN.yml \$HOME/mediamtx.yml.bak.\${ALT}
      sudo systemctl stop mediamtx
      mv \$NEU/mediamtx $BIN
      sudo systemctl start mediamtx
      sleep 6
      systemctl is-active mediamtx
      $BIN --version
      journalctl -u mediamtx --since '-1 min' --no-pager | grep -E 'is running|ERROR' | head -3 || true
      curl -s -m 8 -o /dev/null -w 'HLS=%{http_code}\n' http://127.0.0.1:8888/cam/ || true"
echo "Rollback bei Problemen: alte Version liegt als ~/mediamtx.v<alt>.bak (+ mediamtx.yml.bak.<alt>)"
