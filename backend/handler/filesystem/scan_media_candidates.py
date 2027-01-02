"""Resolve provider media candidates against current suppression records."""


def provider_media_candidates(rom, db_rom_handler):
    from handler.database.provider_media_suppression import candidate_key
    from handler.metadata.rom_media import (
        discover_provider_media,
        normalize_provider_url,
    )

    source = {
        "url_covers": [rom.url_cover] if rom.url_cover else [],
        "url_screenshots": rom.url_screenshots or [],
    }
    # Legacy providers can include local paths; only HTTPS identities are comparable.
    candidates = []
    for key, values in source.items():
        for url in values:
            try:
                discovered, failures = discover_provider_media("provider", {key: [url]})
            except ValueError:
                continue
            if failures:
                continue
            candidates.extend(discovered)
    suppressed = db_rom_handler.get_provider_media_suppressions(rom.id, candidates)
    skipped = {
        (item.url, item.role)
        for item in candidates
        if candidate_key(item) in suppressed
    }

    def allowed(url, role):
        try:
            return (normalize_provider_url(url), role) not in skipped
        except ValueError:
            return True

    return candidates, suppressed, skipped, allowed
