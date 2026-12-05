# Plan 60-02 Summary: Refresh und Rollen

Status: ausgeführt durch Bestandsaudit; keine zusätzliche Produktcode-Änderung
war nötig.

Der aktuelle Stand einschließlich `92fc0270d` erfüllt die festgelegte
Refresh-Matrix: `_hydrate_media_urls()` fragt ausgewählte und konfigurierte
IGDB-, Steam-, SteamGridDB-, ScreenScraper- und LaunchBox-Ursprünge trotz
vorhandenem Inventar getrennt ab, akzeptiert nur ID-bestätigte Antworten und
behält bei Fehlern oder unbestätigten Antworten den jeweiligen Fallback.
Bestätigte Ursprünge werden getrennt gespeichert; die Reconciliation fügt
nicht unterdrückte fehlende Kandidaten hinzu, ohne Uploads, aktive Auswahl,
Platzierung oder aktives Logo zu ersetzen.

`provider_media_projection.py` ordnet ScreenScraper fanart/wheel und
LaunchBox Fanart - Background/Clear Logo bereits Artwork/Logo zu. Libretro
hat keine solche Umwidmung: Snaps sind Screenshots, Logos bleiben Logos und
Named Titles werden durch Plan 60-01 in die bestehende Title-Screen-Strecke
übergeben. ES-DE bleibt ein lokaler Parser; MobyGames, RetroAchievements,
Flashpoint, HLTB, Hasheous, Playmatch und TGDB besitzen keinen erweiterten
bestätigten Remote-Game-Media-Refresh-Vertrag.
