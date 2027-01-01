# Phase 94 Dev UAT handoff

Code revision: `468377d110e2233fc1670c3c593b02e0a5c576fc`. This is the code reviewed independently in 94-VERIFICATION.md. The final documentation commit contains no runtime changes. The orchestrator prepares the Dev environment via the authorized Portainer adapter and performs the browser check. No browser, deployment, real NAS or real catalog mutation was performed by this job.

## Isolated prerequisites

Use an isolated synthetic catalog, not the operator's existing library. Seed two users, one platform, two individually identified games with local synthetic files, and a collection containing both. Provide a synthetic save, state, screenshot and note for the first game. Use separate temporary resource and asset roots and fake data only. The job has not created or retained a running UAT stack or fixture, and therefore supplies no new address or port; use the Dev address reported by the authorized UAT preparation. Do not activate correction or suppression.

## Neu/geändert

1. With both users, inspect the same catalog, game details and collection. Confirm both games and their normal relationships are visible, including the first game's note, screenshot and save/state.
2. In the isolated catalog, add and remove a game from the collection, reload and confirm membership and counts. Change a note and create or update a save, state and screenshot; reload and verify content and relationships.
3. Exercise a synthetic save/state filename collision between users. Confirm the other user's file remains unchanged and the conflict is reported. If testing interrupted saves or simultaneous writes, use two sessions only against the isolated fixture and verify that committed data survives and failed operations preserve the prior file.
4. Run a bounded scan against the isolated two-game source. Confirm ordinary publication and conflict reporting continue to work; do not run a full NAS scan or correct any legacy user entry.

## Nur umgestellt, muss aussehen wie vorher

- Catalog list, game details and collections: desktop and mobile, normal visibility, counts and navigation.
- Save, state and gallery controls: desktop and mobile, existing data and usual permissions.

The human performs the visual comparison; this job did not open a browser or produce screenshots. Future correction preview, confirmation and undo are not implemented in this phase. MySQL and exhaustive readers, external file writers and foreign sessions remain unproven. Filesystem and database are not a single atomic transaction; an unconfirmed commit or crash may leave an orphan. Legacy Asset cleanup is deliberately conservative.

## Bestandene gezielte Dev-UAT – Rückmeldung des Menschen

Der Mensch meldet die gezielte Phase-94-Dev-UAT als **bestanden** auf Revision `4d1b811029322f53f34bea5a5057d2be738ba172`. Der Laufzeitcode entspricht dem unabhängig geprüften Stand `468377d110e2233fc1670c3c593b02e0a5c576fc`; der Unterschied besteht ausschließlich aus Planungsdokumenten. Die Ergebnisse stammen aus dem übergebenen Prüfbericht und wurden von diesem Auftrag nicht selbst im Browser ausgeführt.

- Separate Anwendung mit frischer MariaDB 10.11 und Valkey in privatem Docker-Netz; zwei synthetische N64-Quelldateien waren ausschließlich lesend eingebunden, Ressourcen- und Asset-Verzeichnisse temporär. Weder echter Bestand noch NAS wurden verwendet.
- Fixture-Erkennung und -Zuordnung sowie ein isolierter Scan speicherten beide eindeutigen Spiele; externe Provider waren deaktiviert und die Dateien absichtlich nicht zugeordnet. Der CI-Seed-Helfer benötigte beim Aufruf `disposition=platform`; der Live-Worker lief anschließend asynchron bis zum Abschluss.
- Im Browser sah der Administrator beide Spiele; eine Notiz und das Entfernen und erneute Hinzufügen eines Sammlungsmitglieds blieben erhalten. Beide Testnutzer lasen beide ROMs und die gemeinsame Sammlung. Zwei gleichzeitige Sammlungsanfragen lieferten jeweils HTTP 200 und die erwartete Mitgliedschaft.
- Zwei Sitzungen luden konkurrierend Save und State unter jeweils demselben logischen Dateinamen hoch. Ein Upload gewann, der überlappende erhielt einen wiederholbaren HTTP 503, der spätere Versuch des anderen Nutzers HTTP 409. Die gewonnenen Dateien waren beim authentifizierten Download bytegleich; es existierten genau ein Save und ein State. Beim echten Sammlungsschreibhandler sah eine unabhängige Sitzung eine absichtlich nicht bestätigte Entfernung nicht; nach Rollback blieb das bestätigte Mitglied erhalten.
- Screenshot-Upload und authentifizierter Abruf lieferten HTTP 200; die Vorschau wurde mit natürlicher Breite von 12 px dargestellt. Navigation zu Save, State, Notiz und Medien nach Neuladen sowie die mobile Ansicht bei 390 px wurden geprüft. Ein anfängliches HTTP 401 auf `127.0.0.1` wurde durch eine getrennte Testsitzung auf `localhost` am selben Port behoben; Endpunkt und Vorschau wurden dort bestätigt.

Geprüft wurden ausgewählte Live-Pfade und expliziter Rollback, nicht Prozessabsturz-Wiederaufnahme, MySQL oder eine zukünftige Korrekturpublikation. Frühere bestandene technische Nachweise bleiben gültig. Die gezielte UAT ist weder zentrale Vollregression noch abschließende Freigabe; kein Vollscan, Merge oder Release wurde vorgenommen. Vorschau, bestätigte Korrektur und Rücknahme gehören zum separaten Folgeauftrag.

## Stand after file-size gate correction

Quick `270101-3hi` subsequently refactored route and persistence module boundaries. The passed human UAT above remains tied to `4d1b811029322f53f34bea5a5057d2be738ba172`; no human UAT on the refactored revision is claimed. The Quick summary records route, OpenAPI, method-structure and isolated filesystem/scan evidence. The orchestrator should include collection membership, save/state upload and retrieval, and normal catalog visibility in its current-revision Dev recheck before final approval.

## Sibling fence review correction

Quick `270101-49f` changes the main-sibling fence after the previously accepted UAT. With isolated example ROMs sharing an identified game, the operator should select one main sibling, change the selection to the other, reload and confirm only the selected entry remains main. Technical race and rollback evidence is recorded in the Quick summary; no browser UAT on this revision is claimed.
