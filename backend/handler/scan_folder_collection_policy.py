"""Conservative structural conflicts for local collection decisions."""


def collection_conflicts(state):
    if any(state.get(key) for key in ("descriptors", "disc", "non_independent")):
        return True
    # On PC and PS3, direct unclassified files can be installers, payload or
    # game markers. A directory-only container can still be a collection.
    return state.get("platform_slug") in {"pc", "win", "windows", "ps3"} and bool(
        state.get("other")
    )
