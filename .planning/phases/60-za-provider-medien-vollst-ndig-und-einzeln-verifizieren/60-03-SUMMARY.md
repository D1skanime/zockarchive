# Plan 60-03 Summary: Provider-Matrix und UAT

Status: ausgeführt.

`docs/BACKEND_ARCHITECTURE.md` enthält die vollständige, nach Rollen,
Konfiguration, Evidenzklasse und Grenze getrennte Matrix für IGDB, Steam,
SteamGridDB, ScreenScraper, LaunchBox, MobyGames, RetroAchievements,
Flashpoint, HLTB, Hasheous, Playmatch, ES-DE, Libretro und TGDB. Sie macht
keine Live- oder HTML-Behauptung für LaunchBox und trennt ScreenScraper-
Infrastruktur-Health von authentifiziertem Accountzugriff.

`60-UAT.md` führt die menschlichen Prüfschritte und die verlangte Trennung
zwischen „Neu/geändert“ und „Nur umgestellt, muss aussehen wie vorher“ auf.
Browser-UAT, Live-Provider-Abfragen, Produktion/NAS/Team4S, Merge, Push und
Release blieben ausdrücklich außerhalb dieses Runs.
