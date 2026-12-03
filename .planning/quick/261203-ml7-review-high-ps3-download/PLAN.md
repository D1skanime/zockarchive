---
quick_id: 261203-ml7
job_id: 261203-eb68
phase: 57
status: completed
---

# HIGH-Review: PS3-Serial-Reihenfolge und kleine Mehrdatei-Downloads

## Befund

Der ScreenScraper-Orchestrator führt für PS3 zunächst die dateinamengestützte
`lookup_rom`-Abfrage aus. Damit kann ein unscharfer Treffer eine bestätigte
`PARAM.SFO`-Title-ID überholen. Außerdem veröffentlicht eine bestehende kleine
PS3-Quelle ohne gespeicherte Ordnerinventur keine `preparable`-Capability,
obwohl die autorisierte Manifest-POST die vollständige Inventur gezielt und
mapping-gebunden erzeugen kann.

## Vorgehen

1. Die vorhandene ScreenScraper-Adaptermethode um einen reinen PS3-Serial-Schritt
   ergänzen und ihn im bestehenden sekundären Providerablauf vor Hash- und
   Namensfallback ausführen. Ein fehlender exakter Treffer durchläuft danach
   den unveränderten Fallback, ohne die Serial-Abfrage zu wiederholen.
2. Die serverseitige Vorbereitungs-Eligibility für PS3 ohne verifizierte
   Ordnerinventur auf bekannte, nicht-negative Quellgröße erweitern. Die
   vorhandene POST-Strecke bleibt allein für Mapping-Prüfung, Inventur, Hashes
   und endgültige `>20`-Entscheidung zuständig.
3. Direkte Tests prüfen die Aufrufreihenfolge, den exakten Vorrang, die
   kontrollierte Fallback-Reihenfolge sowie die 19/20/21- und unbekannte
   Inventurgrenze. Danach nur diese Tests und der fokussierte statische Check.

## Grenzen

Keine neue Provider-, Medien-, ZIP- oder Inventurpipeline. Unbekannte oder
stale Inventur wird als `preparable` mit `member_count=0` dargestellt, nie als
fertig oder als behauptete Dateianzahl. Produktive Daten und externe Provider
werden nicht angesprochen.
