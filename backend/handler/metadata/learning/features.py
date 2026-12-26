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
