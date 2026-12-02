---
quick_id: 261202-wt1
title: Phase-56 Manifest-Subprozess-Import diagnostizieren
status: complete
completed: 2026-12-02
---

# Manifest-Subprozess-Import

## Ursache und Korrektur

Der Fehler lag im isolierten Mess-Harness, nicht im Downloader: Die
Subprozesse für Ablauf und ZIP-Offset importierten direkt
`handler.database.base_handler`. Das initialisiert zuerst das breite
`handler.database`-Paket und kann über dessen ROM-/Metadatenimporte den
teilinitialisierten Metadaten-Paketzyklus erreichen, bevor
`UniversalPlatformSlug` definiert ist.

Die ASGI-Fixture hatte dieselbe Umgebung bereits stabilisiert, indem sie
`handler.metadata` vor dem App-Import lädt. Ablauf- und Offset-Subprozess
verwenden nun die gleiche explizite Prelude. Es wurden weder Downloader noch
Manifest- oder Authentifizierungssemantik verändert.

## Nachweis

- Kein Fixture-, ZIP- oder Browserlauf in diesem Quick.
- Der folgende sessionbasierte Harness-Lauf soll den bestehenden vollständigen
  Protokollnachweis übernehmen; frühere Receipts gelten nicht als Erfolg.
