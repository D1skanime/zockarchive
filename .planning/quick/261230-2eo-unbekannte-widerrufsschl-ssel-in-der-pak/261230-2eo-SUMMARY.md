# Unbekannte Widerrufsschlüssel

Die Paketprüfung behandelt auch einen fertigen Widerrufsindex mit fehlendem
semantischem Schlüssel konservativ als unbekannt. Das verhindert, dass solche
Belege versehentlich erneut publiziert werden. Ein kleines isoliertes Beispiel
auf MariaDB und PostgreSQL deckte sowohl den unbekannten als auch den exakt
zugeordneten Fall ab; Scoped Trunk war erfolgreich.
