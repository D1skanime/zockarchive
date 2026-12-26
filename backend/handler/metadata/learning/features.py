"""Stable, explainable metadata-match features.

The learner retains all source text. Normalisation is used only to compare a
bounded candidate set, so identifiers, sequel numbers and editions cannot be
silently discarded before a decision is made.
"""

import re
from dataclasses import asdict, dataclass
from difflib import SequenceMatcher
from typing import Any, Hashable, TypeVar

from unidecode import unidecode

TOKEN_PATTERN = re.compile(r"[a-z0-9]+")
SERIAL_PATTERN = re.compile(r"\b(?:[a-z]{2,8}[\s_-]?\d{3,8}|\d{3,8}[a-z]{2,8})\b")
ROMAN = {"i": 1, "ii": 2, "iii": 3, "iv": 4, "v": 5, "vi": 6, "vii": 7}
EDITION_WORDS = frozenset({"edition", "definitive", "goty", "deluxe", "remaster"})
BASE_GAME_MARKERS = frozenset({"basegame"})
CONTEXT_STOP_WORDS = frozenset(
    {
        "7z",
        "archive",
        "backup",
        "bin",
        "case",
        "chd",
        "complete",
        "control",
        "cue",
        "disc",
        "disk",
        "download",
        "dvd",
        "final",
        "full",
        "game",
        "games",
        "img",
        "install",
        "installer",
        "iso",
        "new",
        "patch",
        "rar",
        "release",
        "retail",
        "rom",
        "roms",
        "setup",
        "test",
        "testing",
        "training",
        "unseen",
        "update",
        "version",
        "wording",
        "zip",
    }
)
REGION_WORDS = frozenset({"europe", "germany", "japan", "ntsc", "pal", "usa", "world"})
LANGUAGE_WORDS = frozenset({"en", "de", "fr", "es", "it", "ja", "english", "german"})
_CONTEXT_FIELDS = ("title", "region", "language", "serial", "edition", "sequel")
_BRACKETED_CONTEXT = re.compile(r"[\[\(\{]([^\]\)\}]{1,120})[\]\)\}]")
_TRAILING_SEQUEL = re.compile(
    r"(?:\s+|\s*-\s*)(?:part\s+|episode\s+)?(\d+|[ivx]+)$", re.IGNORECASE
)
Signal = TypeVar("Signal", bound=Hashable)


@dataclass(frozen=True)
class MatchFeatures:
    title_similarity: float
    token_overlap: float
    sequel_agrees: bool
    edition_agrees: bool
    serial_agrees: bool
    region_agrees: bool
    language_agrees: bool

    def as_dict(self) -> dict[str, float | bool]:
        return asdict(self)

    @classmethod
    def from_dict(cls, value: dict[str, Any]) -> "MatchFeatures":
        return cls(
            title_similarity=float(value.get("title_similarity", 0.0)),
            token_overlap=float(value.get("token_overlap", 0.0)),
            sequel_agrees=bool(value.get("sequel_agrees", False)),
            edition_agrees=bool(value.get("edition_agrees", False)),
            serial_agrees=bool(value.get("serial_agrees", False)),
            region_agrees=bool(value.get("region_agrees", False)),
            language_agrees=bool(value.get("language_agrees", False)),
        )


def normalized_context(value: str) -> str:
    """Return a bounded lookup key without treating it as the source of truth."""
    return " ".join(TOKEN_PATTERN.findall(value.lower()))[:700]


def provider_safe_title(value: str) -> str:
    """Keep a bounded display query without making it an identity assertion."""
    collapsed = " ".join(value.strip().split())
    return collapsed[:700]


def transliterated_title(value: str) -> str | None:
    """Return the existing ASCII-compatible lookup spelling when it differs."""
    transliterated = provider_safe_title(unidecode(value))
    return transliterated if transliterated and transliterated != value else None


def original_source_context(fs_name: str | None, fs_name_no_tags: str | None) -> str:
    """Keep one canonical original filename across learning lifecycle paths."""
    return fs_name or fs_name_no_tags or ""


def community_original_context(source_context: str) -> dict[str, str | None]:
    """Export scan-compatible Community facts without retaining a path."""
    facts = _scan_context_facts(source_context)
    if facts is not None:
        return facts
    return {
        "title": _context_value(source_context) or None,
        "region": None,
        "language": None,
        "serial": None,
        "edition": None,
        "sequel": None,
    }


def community_context_matches(
    source_context: object, original_context: object
) -> tuple[bool, str]:
    """Compare portable Community facts without promoting filename guesses.

    The scanner keeps its original filename for personal-learning behaviour.
    Community evidence has a structured context, though, so this narrow
    boundary parses only ordinary filename decorations and requires every
    protected fact supplied by either side to be present and equal.  Unknown
    syntax is deliberately not guessed into a provider target.
    """
    source = _scan_context_facts(source_context)
    candidate = _community_context_facts(original_context)
    if source is None:
        return False, "unparseable_source_context"
    if candidate is None:
        return False, "invalid_community_context"
    if source["title"] != candidate["title"]:
        return False, "community_context_mismatch"
    for field in _CONTEXT_FIELDS[1:]:
        if source[field] != candidate[field]:
            return False, "community_context_mismatch"
    return True, "community_context_match"


def _community_context_facts(context: object) -> dict[str, str | None] | None:
    if not isinstance(context, dict):
        return None
    values = {field: context.get(field) for field in _CONTEXT_FIELDS}
    if not isinstance(values["title"], str) or not values["title"].strip():
        return None
    if any(
        value is not None and not isinstance(value, str) for value in values.values()
    ):
        return None
    packed_title_facts = _scan_context_facts(values["title"])
    facts = {
        field: (
            _protected_context_value(field, value) if isinstance(value, str) else None
        )
        for field, value in values.items()
    }
    if packed_title_facts is not None:
        for field in _CONTEXT_FIELDS:
            if field == "title":
                facts[field] = packed_title_facts[field]
                continue
            explicit = facts[field]
            packed = packed_title_facts[field]
            if explicit is not None and explicit != packed:
                return None
            facts[field] = packed if explicit is None else explicit
    if not facts["title"] or any(
        value is not None and not value for value in facts.values()
    ):
        return None
    if facts["sequel"] and facts["title"]:
        facts["title"] = re.sub(
            rf"(?:\s+|\s*-\s*){re.escape(facts['sequel'])}$", "", facts["title"]
        ).strip()
    return facts if facts["title"] else None


def _scan_context_facts(source_context: object) -> dict[str, str | None] | None:
    if not isinstance(source_context, str) or not source_context.strip():
        return None
    name = source_context.rsplit("/", 1)[-1].strip()
    if len(name) > 700:
        return None
    stem, dot, suffix = name.rpartition(".")
    if dot and stem and suffix.isalnum() and len(suffix) <= 10:
        name = stem
    bracketed = tuple(_BRACKETED_CONTEXT.findall(name))
    title = _BRACKETED_CONTEXT.sub(" ", name)
    region = _known_context_tokens(bracketed, REGION_WORDS)
    language = _known_context_tokens(bracketed, LANGUAGE_WORDS)
    serials = _serials(name)
    if len(serials) > 1:
        return None
    serial = next(iter(serials), None)
    editions = {
        token for token in _tokens(" ".join(bracketed)) if token in EDITION_WORDS
    }
    edition = " ".join(sorted(editions)) or None
    sequel_match = _TRAILING_SEQUEL.search(title)
    sequel = _context_value(sequel_match.group(1)) if sequel_match else None
    if sequel_match:
        title = title[: sequel_match.start()]
    for value in (serial, edition):
        if value:
            title = re.sub(re.escape(value), " ", title, flags=re.IGNORECASE)
    normalized_title = _context_value(title)
    if not normalized_title:
        return None
    return {
        "title": normalized_title,
        "region": " ".join(sorted(region)) or None,
        "language": " ".join(sorted(language)) or None,
        "serial": serial,
        "edition": edition,
        "sequel": sequel,
    }


def _known_context_tokens(values: tuple[str, ...], allowed: frozenset[str]) -> set[str]:
    tokens = _tokens(" ".join(values))
    normalized = {
        {"english": "en", "german": "de"}.get(token, token)
        for token in tokens
        if token in allowed
    }
    return normalized


def _context_value(value: str) -> str:
    return " ".join(TOKEN_PATTERN.findall(value.casefold()))


def _protected_context_value(field: str, value: str) -> str:
    if field == "serial":
        values = _serials(value)
        return next(iter(values)) if len(values) == 1 else ""
    if field == "region":
        return " ".join(sorted(_known_context_tokens((value,), REGION_WORDS)))
    if field == "language":
        return " ".join(sorted(_known_context_tokens((value,), LANGUAGE_WORDS)))
    if field == "edition":
        return " ".join(sorted(set(_tokens(value)) & EDITION_WORDS))
    return _context_value(value)


def _tokens(value: str) -> set[str]:
    return set(TOKEN_PATTERN.findall(value.lower()))


def context_anchor_tokens(value: str) -> set[str]:
    """Return identity-bearing terms, excluding archive syntax and ordinals."""
    return {
        token
        for token in _tokens(value)
        if len(token) >= 3
        and not token.isdigit()
        and token not in ROMAN
        and token not in CONTEXT_STOP_WORDS
    }


def has_meaningful_context_overlap(
    source: str, confirmed_source: str, *, minimum: int = 2
) -> bool:
    """Require multiple identity-bearing anchors before reusing learned evidence."""
    return (
        len(context_anchor_tokens(source) & context_anchor_tokens(confirmed_source))
        >= minimum
    )


def _is_one_edit_title_token_match(source_token: str, title_token: str) -> bool:
    """Accept only a nonleading long-token edit or adjacent swap."""
    if min(len(source_token), len(title_token)) < 4:
        return False
    length_delta = len(source_token) - len(title_token)
    if abs(length_delta) > 1:
        return False
    if not length_delta:
        mismatches = [
            index
            for index, (source_char, title_char) in enumerate(
                zip(source_token, title_token, strict=True)
            )
            if source_char != title_char
        ]
        if len(mismatches) == 1:
            return mismatches[0] > 0
        if len(mismatches) != 2 or mismatches[1] != mismatches[0] + 1:
            return False
        first = mismatches[0]
        return (
            first > 0
            and source_token[first] == title_token[first + 1]
            and source_token[first + 1] == title_token[first]
        )

    longer, shorter = (
        (source_token, title_token) if length_delta > 0 else (title_token, source_token)
    )
    mismatch = next(
        (
            index
            for index, (longer_char, shorter_char) in enumerate(
                zip(longer, shorter, strict=False)
            )
            if longer_char != shorter_char
        ),
        len(shorter),
    )
    return mismatch > 0 and longer[:mismatch] + longer[mismatch + 1 :] == shorter


def has_candidate_identity_anchor(
    source: str, confirmed_source: str, selected_title: str
) -> bool:
    """Require a source anchor that matches the confirmed game title.

    A repeated local suffix can correlate unrelated filenames. It may support a
    query transformation, but cannot alone make a previously confirmed source
    context an identity candidate for a different game. Only a bounded single
    typo or adjacent transposition can supplement an exact title token.
    """
    source_anchors = context_anchor_tokens(source)
    title_anchors = context_anchor_tokens(selected_title)
    title_anchor_matches = source_anchors & title_anchors or any(
        _is_one_edit_title_token_match(source_token, title_token)
        for source_token in source_anchors
        for title_token in title_anchors
    )
    return has_meaningful_context_overlap(source, confirmed_source) and bool(
        title_anchor_matches
    )


def _numbers(tokens: set[str]) -> set[int]:
    return {
        int(token) if token.isdigit() else ROMAN[token]
        for token in tokens
        if token.isdigit() or token in ROMAN
    }


def _agreement(source: set[Signal], candidate: set[Signal]) -> bool:
    """An absent signal is compatible, an explicit conflict is not."""
    return not source or not candidate or source == candidate


def _is_explicit_base_game(tokens: set[str]) -> bool:
    return bool(BASE_GAME_MARKERS & tokens or {"base", "game"} <= tokens)


def _edition_agreement(source_tokens: set[str], candidate_tokens: set[str]) -> bool:
    """Keep an explicit base-game filename from becoming an expansion match."""
    if _is_explicit_base_game(source_tokens) and not _is_explicit_base_game(
        candidate_tokens
    ):
        return False
    return _agreement(source_tokens & EDITION_WORDS, candidate_tokens & EDITION_WORDS)


def _serial_agreement(source: set[str], candidate: set[str]) -> bool:
    """Require a candidate to retain an explicit source product identifier."""
    return source == candidate if source or candidate else True


def _serials(value: str) -> set[str]:
    return {
        serial.replace(" ", "").replace("_", "").replace("-", "")
        for serial in SERIAL_PATTERN.findall(value.lower())
    }


def extract_features(source: str, candidate: str) -> MatchFeatures:
    """Keep ordinal and edition contradictions visible instead of stripping them."""
    source_tokens, candidate_tokens = _tokens(source), _tokens(candidate)
    union = source_tokens | candidate_tokens
    overlap = len(source_tokens & candidate_tokens) / len(union) if union else 0.0
    source_numbers, candidate_numbers = _numbers(source_tokens), _numbers(
        candidate_tokens
    )
    return MatchFeatures(
        title_similarity=SequenceMatcher(
            None, source.lower(), candidate.lower()
        ).ratio(),
        token_overlap=overlap,
        sequel_agrees=_agreement(source_numbers, candidate_numbers),
        edition_agrees=_edition_agreement(source_tokens, candidate_tokens),
        serial_agrees=_serial_agreement(_serials(source), _serials(candidate)),
        region_agrees=_agreement(
            source_tokens & REGION_WORDS, candidate_tokens & REGION_WORDS
        ),
        language_agrees=_agreement(
            source_tokens & LANGUAGE_WORDS, candidate_tokens & LANGUAGE_WORDS
        ),
    )


def has_dominating_candidate_evidence(
    features: MatchFeatures, alternatives: list[MatchFeatures]
) -> bool:
    """Reject a learned suggestion when a compatible candidate explains more.

    The local model learns broad feature contributions, not a provider-ID truth
    for every candidate. A candidate with no stronger lexical evidence may be
    proposed; a strictly dominated compatible alternative remains open.
    """
    for other in alternatives:
        if other is features or not all(
            (
                other.sequel_agrees,
                other.edition_agrees,
                other.serial_agrees,
                other.region_agrees,
                other.language_agrees,
            )
        ):
            continue
        if (
            other.title_similarity >= features.title_similarity
            and other.token_overlap >= features.token_overlap
            and (
                other.title_similarity > features.title_similarity
                or other.token_overlap > features.token_overlap
            )
        ):
            return True
    return False
