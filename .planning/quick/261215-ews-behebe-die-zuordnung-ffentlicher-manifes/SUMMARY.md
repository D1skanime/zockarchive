---
quick_id: 261215-ews
job_id: 261214-67de
status: complete
---

# Öffentliche Planentry-IDs und native Handoff-Status: Summary

Die Manifestantwort verwendete öffentliche UUIDs für Planeinträge, während
Orderantworten den internen numerischen Fremdschlüssel ausgaben. Dadurch konnte
die Queue auch bei erfolgreich angelegter Order keinen Planeintrag beanspruchen.

Orderantworten geben nun die öffentliche UUID des zugehörigen Manifest-
Planeintrags aus. Der persistierte interne Fremdschlüssel bleibt unverändert und
wird nur serverintern zur Auflösung verwendet. Jeder Manifest-Planeintrag führt
zusätzlich die öffentliche Member-ID, damit die Queue die native Originaldatei-
Adresse eindeutig, ohne Dateiname oder Reihenfolge, der Manifestdatei zuordnet.
Das gilt auch für wiederverwendete bestehende Orders.

Der sichtbare Status `handed_to_browser` wird erst nach erfolgreichem Claim und
dem tatsächlichen Anchor-Handoff gesetzt. Scheitert danach nur die serverseitige
Beobachtung oder der Abschluss, bleibt der Browserausgang ehrlich unbekannt,
statt eine nicht erfolgte Übergabe zu behaupten.

## Nachweise

- Der gezielte Endpoint-Test im unterstützten temporären Phase-34-Harness
  bestand für eine neue und eine wiederverwendete Standard-Order mit zwei
  Originaldateien, öffentlichen Planentry-IDs, Claim und Abschluss über die
  Repository-Sessiongrenze hinweg.
- Die gegen den normalen Dev-Proxy gelesene OpenAPI-Beschreibung weist
  `member_id` und `plan_entry_id` als Strings aus. Die zwei betroffenen
  generierten Frontend-Typen wurden daraus nachvollzogen; der Standard-
  Generatorpfad auf Port 3344 war in dieser Dev-Topologie nicht erreichbar.
- Frontend-Typecheck, Produktionsbuild, gezielter Trunk-Check und
  Whitespace-Prüfung bestanden. Build-Warnungen zu bestehenden `:deep`-Regeln,
  großen Chunks und einer Drittanbieter-`eval`-Stelle blieben unverändert.
- Es wurden keine Dev-Daten, Konten, Quellbestände oder separaten UAT-Ressourcen
  verändert.

## Offen für Root-UAT

Im angemeldeten normalen Dev bei Diablo IV zuerst nur `Diablo IV.nfo` und danach
die 33-Byte-ISO einzeln starten. Für beide muss der Weg Manifest, Order, Claim
und native Browserübergabe ohne Queue-Mappingfehler ablaufen. Größen und die im
Auftrag genannten SHA256-Werte sind gegen die tatsächlich gespeicherten Dateien
zu vergleichen. Browser-Resume, die Dateien-Reiter-NFO-Reconciliation und die
responsive Sichtprüfung bleiben getrennte offene UAT-Punkte.
