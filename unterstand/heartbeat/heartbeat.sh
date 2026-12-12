#!/bin/bash
# Herzschlag an Home Assistant zur Freeze-Diagnose.
# HIER KEIN SECRET: Webhook-ID und HA-URL stehen auf dem Gerät in
# /etc/default/unterstand-heartbeat (siehe heartbeat.example).
# Bei curl-Fehler lokal mitzählen (Gerät ist dann ohnehin nicht erreichbar).
set -a
[ -r /etc/default/unterstand-heartbeat ] && . /etc/default/unterstand-heartbeat
: "${HA_URL:?HA_URL fehlt}" "${UNTERSTAND_WEBHOOK_ID:?WEBHOOK_ID fehlt}"
set +a

TS=$(date -u +%Y-%m-%dT%H:%M:%SZ)
BOOT=$(cut -c1-13 /proc/sys/kernel/random/boot_id | tr -d '-')
UP=$(cut -d. -f1 /proc/uptime)
curl -fsS -m 10 -H 'Content-Type: application/json' \
  -d "{\"boot\":\"$BOOT\",\"up\":$UP,\"ts\":\"$TS\"}" \
  "$HA_URL/api/webhook/$UNTERSTAND_WEBHOOK_ID" \
  || echo "$TS FEHLER" >> /home/pi/heartbeat_fehlschlaege.log
