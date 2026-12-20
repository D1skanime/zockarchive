---
quick_id: 261219-line-limit-auth-user
title: Auth- und User-Module unter dem Zeilenlimit halten
status: complete
created: 2026-12-19
---

# Auth- und User-Zeilenlimit

## Plan

1. Die beiden vom Gate benannten Python-Dateien ohne Verhaltensänderung
   formatneutral straffen.
2. Syntax und gezielte Trunk-Prüfung ausführen, keine Tests starten.
3. Quick-Summary und STATE aktualisieren.

## Verification

- `backend/endpoints/user.py` und `backend/handler/auth/base_handler.py`
  liegen jeweils bei höchstens 450 Zeilen.
- Gezielt Trunk und AST-Syntaxprüfung sind grün.
