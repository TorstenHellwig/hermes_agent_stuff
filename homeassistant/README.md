# Home Assistant — gesicherte Konfiguration

Sicherheitskopien der HA-Konfiguration, die **nicht** im HA-Backup der
UI-Komponenten enthalten ist bzw. bei Host-Verlust fehlen würde.
Exportiert am 2026-12-12 von Hermes gegen HA 2026.12.2 (nur lesend, WS-API).

## Inhalt

| Pfad | Was | Herkunft |
|---|---|---|
| `automations/*.automation.yaml` | 6 UI-Automationen (Export über `automation/config`) | vollständig, Secrets maskiert |
| `packages/vogelhaus.yaml` | KI-Tiererkennung Vogelhaus (Template + ai_task), 15-min-Takt | Live-Kopie vom HA-Host, 12.12 |
| `packages/dewpoint.yaml` | Taupunkt-Sensor + Kellerlüftung + Laufzeit-Statistik Mühlenkeller | Live-Kopie vom HA-Host, 12.12 |

Abgedeckte Automationen: `unterstand_herzschlag`, `pv_inverter_error`,
`pv_error`, `vogelhaus_besuch`, `heizung_vogelhaus_aus`,
`muhlenkeller_taupunktluftung`.

## Maskierung

- Herzschlag-Webhook-ID → `<WEBHOOK_ID_HERZSCHLAG>` (neuen Hook anlegen und
  `/home/pi/heartbeat.sh` auf dem Pi anpassen).
- Die verbliebenen 32-Zeichen-Hexwerte in `heizung_vogelhaus_aus` sind
  Geräte-/Entitäten-Registry-IDs — keine Secrets.

## Restore

UI-Automationen: HA → Automatisierungen → „Neue Automation“ → YAML-Editor,
oder als Paketdatei unter `config/packages/` ablegen (dann KEIN
`id:`-Feld duplicated lassen). Nach Restore Webhook-ID neu setzen.

## Wie aktualisiert werden soll

Export-Skript: Hermes kann die Automationen jederzeit neu ziehen
(WS `automation/config` pro `entity_id`, HASS_TOKEN aus Profil-`.env`).
YAML-Pakete sind über die API nicht auslesbar; Torsten legt die Live-Dateien
nach Änderungen in `~/Nextcloud/Documents/Dev/hermes_exchange/` ab — von dort
werden sie byte-identisch hierher übernommen.
