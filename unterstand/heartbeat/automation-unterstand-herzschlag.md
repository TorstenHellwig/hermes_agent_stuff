# HA-Seite des Herzschlags — Doku-Template
# Die live laufende Automation liegt in Home Assistant (UI-bestanden,
# automation.unterstand_herzschlag). Dieses Template beschreibt sie; <WEBHOOK_ID>
# ist die Webhook-ID aus der laufenden Automation (Einstellungen ->
# Automatisierungen -> Unterstand Herzschlag -> Auslöser).
#
# Webhook-Trigger in HA: POST /api/webhook/<WEBHOOK_ID>
# Payload (vom Pi): {"boot": "<boot_id kurz>", "up": <uptime s>, "ts": "<ISO UTC>"}
#
# Automation:
#   trigger: webhook (id: <WEBHOOK_ID>)
#   action:
#     - logbook: Meldung mit boot_id + uptime  (damit ist jede Heartbeat-Luecke
#       und jeder Bootzeitpunkt im HA-Logbuch nachvollziehbar)
#
# 12.12.2026 end-to-end verifiziert (Timer-Feuer 45s nach Boot im Logbuch).
