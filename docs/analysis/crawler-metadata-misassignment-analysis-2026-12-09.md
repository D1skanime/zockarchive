# Analyse der Fehlzuordnungen beim Crawlen

Stand: 09.12.2026. Diese Analyse ist ausschließlich lesend. Sie basiert auf
dem Quellstand dieses Branches sowie `SELECT`-Abfragen gegen den dauerhaften
`pgdp`-Dev-Stack. Es gab keine Provider-Anfragen, keine Scans, keine
Browser-Automatisierung und keine Änderung an Produktcode oder Datenbank.

## Kurzfazit

Der größte nachweisbare Engpass ist nicht ein einzelner String-Algorithmus,
sondern fehlende Entscheidungsprovenienz: ZA speichert die gewählte Provider-ID,
nicht jedoch Suchbegriff, Kandidatenmenge, Score, Rangabstand, Quelle der Wahl
oder eine Kennzeichnung für eine manuelle Korrektur. Im kleinen Dev-Datensatz
sind 7 von 48 Spielen ohne primäre Provider-ID. Nur für eines ist ein echter
Provider-`no_match` nachweisbar; für die anderen sechs lässt sich aus den
vorhandenen Daten nicht entscheiden, ob keine Suche stattfand, ein Provider
nicht aktiv war oder kein Treffer zurückkam.

Die dringendste Verbesserung ist daher eine nachvollziehbare,
mehrsignalige Zuordnungsentscheidung mit persistierter Provenienz und drei
Ausgängen. Fortsetzungs- und Editionslogik ist der erste fachliche Hinweisgeber
für diese Entscheidung. Gelernt wiederverwendete Korrekturen sind danach ein
hoher Nutzen bei geringem Risiko. Ein bloßer Wechsel zu RapidFuzz lohnt sich als
technische Konsolidierung, löst aber die beobachtete Fortsetzungsmehrdeutigkeit
nicht allein.

## Messbasis und Grenzen

Die relevanten Persistenzfelder liegen in `roms` und `platforms`. Abgefragt
wurden nur diese Tabellen sowie `scan_metadata_retries` und
`scan_operation_items`. Die Abfragen hatten folgende Form:

```sql
SELECT COUNT(*) FROM roms;
SELECT COUNT(*) FROM roms WHERE /* alle primären Provider-ID-Felder sind NULL */;
SELECT provider, outcome, COUNT(DISTINCT rom_id)
FROM scan_metadata_retries GROUP BY provider, outcome;
SELECT p.slug, COUNT(*), SUM(/* keine Provider-ID */)
FROM roms r JOIN platforms p ON p.id = r.platform_id GROUP BY p.slug;
```

Ergebnis: 48 ROM-Datensätze, davon 7 ohne eine der gespeicherten primären IDs
(IGDB, Steam, SteamGridDB, LaunchBox, ScreenScraper, MobyGames, RA, Hasheous,
TGDB, Flashpoint, HLTB oder Libretro). Sechs davon liegen auf PS3, einer auf
Windows. Die Rohdaten sind kein gelabelter Fehlerdatensatz. Insbesondere sind
Namensabweichungen, mehrere IDs oder ein späteres `updated_at` kein Beweis für
eine Fehlzuordnung.

Eine manuelle Korrektur ist im heutigen Datenmodell nicht retrospektiv sicher
erkennbar. Die manuelle Route akzeptiert Provider-IDs und lädt dann
Providerdetails nach (`backend/endpoints/roms/__init__.py:1716-1890`); ihre
Nachbearbeitung erkennt die manuelle Auswahl nur im Request und sendet optional
einen PlayMatch-Hinweis (`backend/endpoints/roms/manual_match.py:18-51`). Weder
`roms` noch die Scan-Tabellen speichern Akteur, Auswahlmodus, Kandidaten,
Score oder den ursprünglichen Suchbegriff. `manual_metadata` kennzeichnet
manuell gepflegte Textfelder, nicht die Herkunft einer Provider-ID. Damit ist
die verlangte Sammlung „von Hand korrigierter Zuordnungen“ aus bestehenden
Daten nicht möglich, ohne Fälle zu erfinden.

## Alle Stellen, die Namen einem Spieleintrag zuordnen

| Stelle                                                                           | Verfahren                                                                                               |                                                     Schwelle | Gleichstand, Unsicherheit und Ergebnis                                                                                                           |
| -------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------- | -----------------------------------------------------------: | ------------------------------------------------------------------------------------------------------------------------------------------------ |
| `backend/handler/metadata/metadata_search.py:83-104`                             | Kleinschreibung, `_` zu Leerzeichen, optionale Artikelentfernung, Satzzeichen- und Akzentnormalisierung |                                                            - | Vorverarbeitung, keine Auswahl                                                                                                                   |
| `metadata_search.py:150-196`                                                     | `strsimpy` Jaro-Winkler über normalisierte Namen                                                        |                                                0,75 Standard | Nur strikt höherer Score ersetzt den bisherigen Treffer, gleicher Score bleibt beim zuerst gelieferten Kandidaten; darunter `None`               |
| `igdb_handler.py:145-147,157-239,284-345`                                        | `(igdb-N)` exakt, sonst Jaro-Winkler auf plattformgefilterten Ergebnissen                               | 0,75, mit `EXACT_MATCH_SCORE=1,0` für Prefix-Superset-Schutz | erster Name pro Index gewinnt; Suchraum wird erweitert; nicht-exakter bester Treffer kann akzeptiert werden, solange er kein Prefix-Superset ist |
| `moby_handler.py:99-130,154-246`                                                 | `(moby-N)` exakt, sonst Jaro-Winkler                                                                    |                                                         0,60 | gleicher Titel nimmt kleinere Moby-ID; sonst kein Treffer                                                                                        |
| `ss_handler.py:91-126,239-395`, `ss_scan_state.py:34-48`                         | ScreenScraper-ID oder PS3-Serienkennung exakt, sonst Jaro-Winkler                                       |                                                         0,75 | `notgame` wird verworfen, gleicher Anzeigename nimmt kleinere ID, darunter kein Treffer                                                          |
| `steam_handler.py:97-139,200-246`                                                | Dateiname ohne Tags, ggf. Wortgrenzen einfügen, Jaro-Winkler über App-Suche und Detailprüfung           |                                                         0,85 | Kandidaten werden nacheinander probiert; es gibt keine Mindestlücke zum Zweitplatzierten                                                         |
| `sgdb_handler.py:159-220`                                                        | Jaro-Winkler                                                                                            |                                                         0,98 | gleicher Name nimmt kleinere SGDB-ID; erster akzeptierter Kandidat gewinnt; Providerfehler wird als kein Treffer behandelt                       |
| `flashpoint_handler.py:235-300`                                                  | UUID-Tag exakt, sonst Jaro-Winkler                                                                      |                                                         0,75 | darunter kein Treffer                                                                                                                            |
| `hltb_handler.py:424-492`                                                        | Jaro-Winkler                                                                                            |                                                         0,85 | darunter kein Treffer                                                                                                                            |
| `libretro_handler.py:75-136`                                                     | Jaro-Winkler gegen lokale Asset-Liste                                                                   |                                                         0,80 | darunter kein Treffer                                                                                                                            |
| `ra_handler.py:149-274`                                                          | `(ra-N)` exakt oder Inhalts-Hash                                                                        |                                                            - | kein fuzzy Namensfallback                                                                                                                        |
| `gamelist_handler.py:481 ff.`                                                    | Eintrag aus Gamelist/Dateiidentität                                                                     |                                                            - | fehlender Eintrag bleibt ohne Ergebnis                                                                                                           |
| `launchbox_handler/handler.py:72-255,257 ff.`                                    | quellspezifische Lookup-Logik, manuelle Kandidatensuche                                                 |                            kein globaler Wrapper-Schwellwert | keine universelle fuzzy Entscheidung im ZA-Wrapper                                                                                               |
| `pc_match_handler.py:74-122,173-234`                                             | sammelt Kandidaten für Review; nur genau ein verwandter IGDB-DLC kann automatisch verbunden werden      |                                             Kardinalität = 1 | normale PC-Kandidaten werden nicht automatisch persistiert                                                                                       |
| `pc_match_handler.py:276-455`                                                    | `difflib.SequenceMatcher.ratio()` für Steam-DLC/PC-Titel plus Typ- und Eltern-ID-Prüfung                |                                                         0,90 | nur exakt ein validierter Kandidat wird zurückgegeben, sonst offen                                                                               |
| `scan_metadata_primary_providers.py:53-239`, `scan_metadata_pipeline.py:240-336` | Orchestrierung nach ausgewählten Quellen, Plattform, Scanmodus und vorhandenen IDs                      |                                              quellenabhängig | nicht ausgewählte, deaktivierte oder unzulässige Quelle wird nicht aufgerufen, das ist kein negativer Suchbefund                                 |
| `endpoints/roms/__init__.py:1669-1890`                                           | menschlich eingegebene ID, danach detailgenauer Providerabruf                                           |                                                   gültige ID | nur explizites Unmatch leert Zuordnung; das Mapping wird nicht als Lernregel gespeichert                                                         |

`backend/endpoints/search.py:52-270` liefert parallel Kandidaten für die
manuelle Auswahl. Der Endpunkt nimmt selbst keine automatische Zuordnung vor.

## Beobachtete fehlende und falsche Zuordnungen

Die sieben Datensätze ohne Provider-ID sind der einzige vollständig und
reproduzierbar abgrenzbare Fallbestand. Von ihnen ist `Resistance - Fall of Man`
der einzige Fall mit einer Retry-Zeile `ScreenScraper:no_match`. Fünf fachlich
plausible Einträge haben keine Retry-Zeile und bleiben daher Ursache unbekannt.
Zwei `KI57ce Rename ...`-Einträge sind erkennbare Dev-Reconciliation-Fixtures,
keine Titel-Fehlzuordnung. Es wurde kein gespeicherter Fall gefunden, bei dem
Jahr oder Plattform dem zugeordneten Providerobjekt widerspricht: Das
Providerobjekt selbst ist nicht als normalisierte, vergleichbare Gegenreferenz
im relationalen Modell vorhanden, und ein Live-Vergleich ist nicht zulässig.

| Ursache                                                  |         Fälle | Anteil der 7 offenen IDs | Befund                                                                                                |
| -------------------------------------------------------- | ------------: | -----------------------: | ----------------------------------------------------------------------------------------------------- |
| Quelle liefert nichts                                    |             1 |                   14,3 % | ScreenScraper-`no_match` für `Resistance - Fall of Man`                                               |
| Quelle nicht aufgerufen oder Ursache nicht protokolliert |             4 |                   57,1 % | fachlich plausible Einträge ohne Retry-Provenienz, daher nicht weiter klassifizierbar                 |
| Sonstiges, bewusste Dev-Reconciliation-Fixture           |             2 |                   28,6 % | zwei `KI57ce Rename ...`-Datensätze                                                                   |
| Fortsetzung/Nummer                                       | 0 nachweisbar |                      0 % | 11 Datensätze tragen Nummerntokens, aber die sichtbaren Beispiele sind korrekt zugeordnet             |
| Edition/Zusatz                                           | 0 nachweisbar |                      0 % | 3 Editionstitel, darunter korrektes `Age of Empires II Definitive Edition` und `Uncharted 3 ... GOTY` |
| verschmutzter Ordner-/Dateiname                          | 0 nachweisbar |                      0 % | 1 Release-Marker (`RUNE`) ist korrekt mit `Castlevania: Belmont's Curse` verbunden                    |
| falsches Jahr/falsche Plattform                          | 0 nachweisbar |                      0 % | ohne vergleichbare Providerobjekte nicht belastbar prüfbar                                            |
| Quellen widersprechen sich                               | 0 nachweisbar |                      0 % | keine Kandidaten-/Score-Historie und keine Live-Nachfrage erlaubt                                     |

Die Nullen sind keine Behauptung, dass diese Fehlerarten nicht vorkommen. Sie
bedeuten nur, dass der kleine, unlabelled Dev-Stack sie nicht beweist. Für eine
belastbare Fehlerquote braucht ZA künftig eine Auswahlprovenienz und eine
abgenommene Korrekturliste.

## Quellen gegeneinander bestätigen

40 von 48 Datensätzen haben mindestens zwei der primären Provider-IDs. Die
Überlappungen betragen IGDB+Steam 14, IGDB+SteamGridDB 37 und
IGDB+ScreenScraper 9. Das belegt vorhandenes Bestätigungspotenzial, nicht die
semantische Richtigkeit beider IDs. IGDBs Steam-ID wird heute nicht allgemein
als Vertrauenserhöhung genutzt. Verwendet werden nur gezielte Belege: ein
PlayMatch- oder Hasheous-Hinweis kann direkt eine IGDB-ID liefern
(`scan_metadata_primary_providers.py:77-113`) und PC-DLCs prüfen Steam-Typ und
Eltern-App (`pc_match_handler.py:276-455`).

## RapidFuzz-Stichprobe

Die Vergleichsstichprobe lief lokal und wegwerfbar mit `uv run --with rapidfuzz
--with strsimpy`; sie änderte keine Projektabhängigkeit. Werte sind auf drei
Stellen gerundet.

| Suchbegriff, Vergleichskandidat                                      |   strsimpy JW |  RapidFuzz JW | SequenceMatcher | RapidFuzz ratio | Interpretation                                         |
| -------------------------------------------------------------------- | ------------: | ------------: | --------------: | --------------: | ------------------------------------------------------ |
| `Diablo` zu `Diablo II` / `Diablo IV`                                | 0,956 / 0,956 | 0,933 / 0,933 |   0,800 / 0,800 |   0,800 / 0,800 | beide Fortsetzungen gleich, keine sichere Auswahl      |
| `Diablo II` zu `Diablo IV`                                           |         0,985 |         0,956 |           0,889 |           0,889 | alle Werte bleiben hoch, Nummernsemantik fehlt         |
| `Age of Empires II Definitive Edition` zu Satzzeichenvariante        |         0,995 |         0,995 |           0,986 |           0,986 | stabile richtige Edition                               |
| `Uncharted Drakes Fortune BCES00065` zu `Uncharted: Drake's Fortune` |         0,909 |         0,926 |           0,800 |           0,800 | RapidFuzz JW erhöht diesen richtigen Kandidaten leicht |
| `Castlevania Belmonts Curse RUNE` zu `Castlevania: Belmont's Curse`  |         0,950 |         0,953 |           0,881 |           0,881 | Release-Tag ist beherrschbar, sofern erkannt/entfernt  |

In der Stichprobe blieb der erstplatzierte Kandidat gleich. Ein Ersatz kann
`strsimpy` und `difflib` auf eine gepflegte Bibliothek vereinheitlichen und
RapidFuzz ist typischerweise schneller, aber er ist keine fachliche Lösung für
`Diablo` gegen `Diablo II`/`IV`. Die unterschiedlichen Jaro-Winkler-Werte zeigen
außerdem, dass Schwellen beim Wechsel neu kalibriert werden müssen.

## Empfehlung und Reihenfolge

1. **Entscheidungsprovenienz und Mehrsignal-Sicherheit zuerst**, hoher Nutzen,
   mittlerer bis hoher Aufwand. Ohne sie bleiben spätere Fehler nicht messbar und
   manuelle Korrekturen nicht lernbar.
2. **Fortsetzungen und Editionen als explizite Merkmale**, hoher Nutzen,
   mittlerer Aufwand. Die Exposition ist messbar (11 Nummern-, 3 Editionsnamen)
   und die Stichprobe zeigt, warum reine Ähnlichkeit nicht reicht.
3. **Gelernte Korrekturen, Ordnername zu Spiel-ID**, hoher lokaler Nutzen,
   niedriger bis mittlerer Aufwand. Sie sind besonders sicher, wenn dieselbe
   Plattform, bereinigter Quellname und derselbe Inhalt/Ordnerkontext erneut
   auftreten. Vorbedingung ist ein auditierbares, widerrufbares Mapping.
4. **RapidFuzz als Teil von 1/2**, niedriger Aufwand. Nicht als eigene
   Qualitätsmaßnahme priorisieren, sondern bei der neuen Score-Schicht mit
   Kalibrierung übernehmen.

### Deterministisches, bayesianisches Entscheidungsmodell

Für jedes Kandidatenpaar `Spiel, Kandidat` wird ein transparenter Log-Odds-Score
gebildet. Eine konservative Vorannahme für einen beliebigen Suchtreffer ist
beispielsweise `P(richtig)=0,10`; die Basis lautet
`logit(0,10)`. Jeder Hinweis addiert einen vorab versionierten,
aus Korrekturfällen geschätzten Log-Likelihood-Beitrag:

- normalisierte Titelähnlichkeit in Buckets, zum Beispiel <0,80, 0,80-0,90,
  0,90-0,97 und >=0,97;
- exakte und widerspruchsfreie Nummern-/Roman-Numeral-Tokens;
- exakte Editionstokens, wobei fehlende Edition bei einem Kandidaten eine
  negative Evidenz ist;
- Plattformkompatibilität und kontrollierte Plattformfamilien;
- Jahresdifferenz in Buckets, nur wenn beide Jahre vorhanden sind;
- bestätigende, voneinander ausreichend unabhängige Provider-IDs;
- eine explizite, nicht widerrufene Lernregel als starkes, aber prüfbares Signal.

Quellen, die dieselbe Upstream-ID kopieren, dürfen nicht mehrfach als
unabhängig zählen. Ohne mindestens zwei Hinweisarten oder einen expliziten,
verifizierten ID-Beleg bleibt der Ausgang offen. Startschwellen sollten nicht
willkürlich als Wahrscheinlichkeit ausgegeben werden: Mit einer gelabelten
Korrekturmenge sind sie gegen Präzision zu kalibrieren. Bis dahin ist als
vorsichtige Betriebsregel sinnvoll: nur bei `P >= 0,995` und einem Abstand von
mindestens 0,10 zum Zweitplatzierten automatisch zuordnen, bei `0,80 <= P <
0,995` als Vorschlag zeigen, darunter offen lassen. Jeder Wert, jede
Gewichtstabelle und die Modellversion gehören in die Zuordnungsprovenienz.

## Entwurf für den Folgeauftrag

**Titel:** „ZA: nachvollziehbare Mehrsignal-Zuordnung und wiederverwendbare
Korrekturen“.

**Umfang:**

- Persistiertes, revisionsfähiges Zuordnungsereignis mit Quellname,
  normalisierter Form, Kandidaten-IDs, Signal-Buckets, Scores,
  Entscheidungsklasse und Kennzeichnung manuell/automatisch.
- Eine widerrufbare, plattformgebundene Lernregel für ausdrücklich bestätigte
  Ordner-/Dateinamen.
- Tokenisierung für Zahlen, römische Zahlen und definierte Editionsbegriffe;
  kein unkontrolliertes Entfernen von Wörtern.
- Deterministischer Mehrsignal-Scorer, konservative Vorschlagsoberfläche und
  abgestimmte RapidFuzz-Implementierung.
- Migration oder Kompatibilitätsstrategie für bestehende IDs ohne deren
  Herkunft nachträglich zu erfinden.

**Nicht enthalten:** Massen-Nachzuordnung alter Bestände, externe
Provider-Massenanfragen, automatisches Überschreiben bestehender manueller
Auswahlen oder Änderung von Spiel-/Medienbeständen.

**Abnahme:** Eine kuratierte, lokal gespeicherte Fehlerstichprobe mit Nummern,
Editionen, Release-Tags, Plattform- und Jahreskonflikten. Der Mensch prüft im
Browser: eindeutige Fälle werden automatisiert gesetzt, mittlere Sicherheit
wird nur vorgeschlagen, widersprüchliche Fälle bleiben offen, eine bestätigte
Korrektur wird beim gleichen Plattform- und Namenkontext wiederverwendet und
ist widerrufbar. Erst nach dieser Abnahme folgen die Tests.

## Bekannte Messlücken

- Keine historische Quelle sagt, ob eine bestehende ID automatisch oder manuell
  gewählt wurde.
- Keine Kandidatenlisten, Scores oder Zweitplatzierten werden gespeichert.
- Die kleine Dev-Datenmenge erlaubt keine allgemeine Fehlerquote und keine
  statistisch belastbare Gewichtsschätzung.
- Externe Katalogdaten wurden absichtlich nicht live abgefragt, daher gibt es
  keinen neuen Jahr-/Plattformabgleich gegen Providerantworten.
