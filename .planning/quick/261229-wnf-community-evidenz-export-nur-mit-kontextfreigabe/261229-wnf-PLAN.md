---
type: quick
status: in_progress
---
# Private Quellkontexte beim Entwurfsexport schützen

Befund: Das bestehende lokale Entwurfsformat projiziert Lernbelege allein anhand
von `rights_confirmed`. Diese Aussage belegt weder eine abgeschlossene redaktionelle
Prüfung noch, dass die enthaltenen ursprünglichen Kontexte öffentlich sind.

- Für Lernbeleg-Entwurfsfelder eine eigene, explizite Kontextfreigabe speichern;
  bisherige Felder erhalten sicher `false`, Änderungen benötigen eine neue Revision.
- Lernbelege nur nach redaktioneller Freigabe und zusätzlicher Bestätigung des
  öffentlichen Kontexts exportieren. Nicht freigegebene Felder sichtbar ausschließen.
- In der bestehenden Vorschlagsoberfläche die Kontextfreigabe getrennt vom
  Nutzungsrecht abfragen; anderen Feldern keine solche Freigabe unterstellen.
- Aktuelle und frühere Kontextfreigabe in der Einzelprüfung und ihrem Verlauf
  sichtbar machen, ohne Rohkontexte hinzuzufügen.
- Migration auf beiden isolierten Datenbanktypen sowie begrenzten synthetischen
  Exportpfad beobachten; scoped lint/typecheck. Keine Tests oder Browser vor UAT.
