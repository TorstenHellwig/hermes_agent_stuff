# Audit: Verwaiste Entity-Referenzen (Stand 2026-12-12)

Geprüft: 127 Automationen, 4 Skripte, Better Thermostat (16 Entries), alle geladenen
Config-Entries (Diagnostik-API), ~8.300 Entities (Registry ∪ States ∪ Services).
Reine Lesung über die API — nichts geändert.

## A) Tippfehler-/Umbenennungsopfer — Nachfolger eindeutig, Fix 1:1 möglich

| Automation | Tote Referenz | Live-Nachfolger |
|---|---|---|
| automation.klimaanlage_an / _aus (derz. off) | sensor.temp_og_schlafzimmer_temperature | sensor.og_schlafzimmer_temp_temperature |
| automation.mideadehumidifier_mode_change / _fan_speed_change, automation.input_select_dehumidifier_modes_change / _fan_mode_change | humidifier.midea_dehumidifier_153931628624505 | humidifier.entfeuchter |
| automation.muhlenkeller_taupunktluftung (läuft aktiv!) | timer.subfloor_centre_fan_running, timer.subfloor_centre_fan_paused | timer.kellerluefter_lauft, timer.kellerluftung_pausiert |
| automation.busylight_green / _red | switch.steckdose_og | switch.og_steckdose |
| automation.licht_muhlenzimmer_prov | switch.schwibbbogen | switch.eg_schwibbbogen |
| automation.sonne_brennt_dachfester_rollo_zu | sensor.temperatur_aussen | sensor.temperatur_aussen_temperature |

Diese Automationen feuern teils noch (andere Trigger funktionieren), aber die
Aktionen/Schritte mit der toten Referenz laufen still ins Leere.

## B) Quell-Sensoren komplett verschwunden — erst Ziel klären

| Referenz (benutzt in) | Befund |
|---|---|
| sensor.temp_ug_bad_humidity (automation.lufter_ug_bad_ein, automation.lufter_bad_eg_aus, automation.eg_gaeste_bad_licht_an) | Kein einziger `*.ug_*`-Sensor existiert noch |
| sensor.temp_ug_schlafzimmer_humidity (automation.lufter_ug_bad_ein) | dito |
| sensor.temp_ug_buro_bad_temperature (automation.buro_badfenster_schliessen) | dito |

Kandidat als Ersatz: sensor.muehlenkeller_muehlenkeller_humidity/_temperatur
(einziges UG-Pendant; misst gerade 9,3 °C / 99,9 % — Plausibilität prüfen).

## C) Gerät umgebaut — Nachfolger unklar

| Referenz (benutzt in) | Bestand heute |
|---|---|
| switch.hoftor_controller_tor_auf / _zu (automation.tor_auf / _tor_zu) | nur noch switch.hoftor_gehflugel_switch_0, light.hoftor_controller_torlicht |
| notify.mobile_app_eg_muehlenzimmer_panel (automation.tts_benachrichtigung) | nur mobile_app_panel_og (+ scheune, tablets); Mühlenzimmer-Panel meldet kein notify mehr |

## D) Unauffällig / kein Handlungsbedarf

- `notify.mobile_app_` in low_battery_notifications_actions: String-Template, kein Fehler.
- entry[kia_uvo] `datetime.time`, entry[ESPHome] `sensor.dht`: Diagnose-Beispieltexte.
- entry[mqtt] Dutzende `binary_sensor.*_contact` mit Umlauten: die URSPRÜNGLICHEN
  Discovery-Namen der Fenster-Sensoren, die Torsten umbenannt hat. Dedup über
  unique_id → kosmetisch, keine Doppler.

## Better Thermostat

Keine fehlenden Sensoren (alle 16 Entries versorgt). Namens inconsistencies:
- Gäste-Räume ohne `gaeste`-Präfix (eg_bad…, eg_schlafzimmer…, eg_wohnzimmer…)
- EG Küche UND EG Wohnzimmer nutzen beide sensor.eg_muhlenzimmer_temp_* —
  bei offenem Grundriss ok, sonst Versehen.
- `buro` (UE) statt `buero` uneinheitlich.

## Nachziehen, wenn climate.yaml & Co. auditiert werden sollen

YAML-Pakete (packages/*.yaml incl. climate.yaml, sensor-Automationen am Dateiende
von dewpoint.yaml) sind API-seitig unsichtbar — bei Bedarf in
`~/Nextcloud/Documents/Dev/hermes_exchange/` legen.

*Hinweis dewpoint.yaml: die Datei endet mit leerem `automation:`-Schlüssel —
die Taupunktautomation liegt inzwischen in der UI; der leere Schlüssel ist
harmlos, kann beim nächsten Audit-Schnitt raus.*

---

# Re-Audit nach Aufräumen (12.12.2026, abends)

Erneut vollscaniert: 123 Automationen (4 wurden entfernt), 4 Skripte, Better
Thermostat, alle geladenen Config-Entries. BT ist komplett sauber; die
Raum-Teilung Küche/Wohnzimmer auf `sensor.eg_muhlenzimmer_temp_*` ist laut
Torsten **beabsichtigt** (offener Grundriss).

Kategorie A ist vollständig behoben (Taupunktlüftung nutzt jetzt
`timer.kellerluefter_lauft`/`timer.kellerluftung_pausiert`, Verifikations-Stichprobe
bestanden). Verbleibende Fundstellen:

| Automation | Tote Referenz | Befund / Vorschlag |
|---|---|---|
| automation.tor_zu (lief 12.12. 12:49) | switch.hoftor_controller_tor_zu | `switch.tor_auf` wurde auf `switch.tor_auf_shelly_switch_0` umgestellt — für `tor_zu` fehlt derselbe Tausch auf **`switch.tor_zu_shelly_switch_0`** (existiert) |
| automation.lufter_bad_eg_aus (lief 12.12. 17:55) | sensor.temp_ug_bad_humidity | Restexemplar: die anderen Referenzen zeigen schon auf `sensor.eg_bad_temp_humidity` — toter Rest kann raus/ersetzt werden |
| automation.lufter_ug_bad_ein (zuletzt 29.11.) | sensor.temp_ug_schlafzimmer_humidity | UG-Sensor existiert nicht mehr und hat keinen Nachfolger — Ziel erst klären (oder Bedingung entfernen) |
| automation.tts_benachrichtigung (state: off) | notify.mobile_app_eg_muehlenzimmer_panel | Service existiert nicht mehr; falls die Automation reaktiviert werden soll, Ziel auf einen vorhandenen notify-Dienst setzen (z. B. `notify.mobile_app_panel_og`) |

**Keine Defekte** (nur Scan-Artefakte, nichts zu tun):

- `notify.mobile_app_` in `low_battery_notifications_actions` = dynamisches
  Template `notify.mobile_app_{{ device_attr(...) | slugify }}`, funktioniert.
- Umlaut-Entity-Namen im MQTT-Entry: Discovery-Payloads mit den
  Ursprungsnamen der umbenannten Fenstersensoren — nur Altlast im Klartext,
  keine aktive Referenz.
- `datetime.time` (kia_uvo) und `sensor.dht` (ESPHome-Komponentenname im
  ESPHome-Device-Builder-Diagnostic) sind Integrations-Rauschen.

## Abschluss (dritter Scan, nach Final-Rundgang)

`tor_zu` und `lufter_bad_eg_aus` sind behoben. Kontext von Torsten: Die
Controller-eigenen Tor-Relais sind defekt und wurden durch Shelly-Relais
ersetzt; die UG-Sensoren sind zu EG-Sensoren geworden.

Ein Einzelfund blieb: **automation.lufter_ug_bad_ein** („Lüfter Gäste Bad
ein"), IF-Bedingung Spiegelheizung — im Trigger schon migriert, hier noch:

```yaml
{{ states('sensor.eg_bad_temp_humidity')|float > states('sensor.temp_ug_schlafzimmer_humidity')|float + 2 }}
```

→ **Behoben** (Vierter Scan, per YAML-Edit): Bedingung nutzt jetzt
`sensor.eg_schlafzimmer_temp_humidity`, verifiziert. Damit sind alle
toten Sensor-/Schalter-Referenzen aus Automationen und Skripten raus.

Offene Entscheidung (kein Fehler): `automation.tts_benachrichtigung`
(deaktiviert) zeigt weiter auf `notify.mobile_app_eg_muehlenzimmer_panel` —
Versuch, Sprachausgabe auf die NSPanels zu bauen; **bewusst für später
zurückgestellt** (Stand 12.12.2026). Beim Wieder-Aufgreifen: notify-Ziel auf
ein vorhandenes Panel (`notify.mobile_app_panel_og`) setzen bzw. TTS direkt
über die Panel-Media-Player spielen.
