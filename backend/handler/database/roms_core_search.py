# mypy: disable-error-code="name-defined, attr-defined, var-annotated"
# ruff: noqa: F403, F405
from .roms_shared import *


class RomCoreSearchMixin:
    def _build_fulltext_boolean_query(self, term: str) -> str | None:
        words = FULLTEXT_BOOLEAN_OPERATORS_REGEX.sub(" ", term).split()
        if not words or any(len(word) < FULLTEXT_MIN_TOKEN_SIZE for word in words):
            return None
        return " ".join(f"+{word}*" for word in words)

    def _build_fulltext_relevance(self, search_term: str) -> str | None:
        parts: list[str] = []
        for term in search_term.split("|"):
            words = FULLTEXT_BOOLEAN_OPERATORS_REGEX.sub(" ", term).split()
            if len(words) > 1:
                parts.append('"' + " ".join(words) + '"')
        return " ".join(parts) if parts else None

    def _build_name_conditions(self, terms: Sequence[str]) -> list[Any]:
        """Match the term against the ROM's name and filename."""
        if ROMM_DB_DRIVER in ("mariadb", "mysql"):
            match_clauses: list[Any] = []
            for idx, term in enumerate(terms):
                boolean_query = self._build_fulltext_boolean_query(term)
                if boolean_query is None:
                    match_clauses = []
                    break

                digest = hashlib.blake2s(term.encode(), digest_size=4).hexdigest()
                param = f"fulltext_search_{digest}_{idx}"
                match_clauses.append(
                    text(
                        f"MATCH(roms.name, roms.fs_name) "
                        f"AGAINST(:{param} IN BOOLEAN MODE)"
                    ).bindparams(**{param: boolean_query})
                )
            if match_clauses:
                return match_clauses

        # psql and full-text fallback
        term_conditions = []
        for term in terms:
            word_conditions = [
                or_(Rom.fs_name.ilike(f"%{word}%"), Rom.name.ilike(f"%{word}%"))
                for word in term.split()
            ]
            if word_conditions:
                term_conditions.append(and_(*word_conditions))
        return term_conditions

    def _build_hash_selects(self, terms: Iterable[str]) -> list[Select]:
        """Id-yielding selects for terms shaped like a hash digest.

        A ROM's own hashes and its files' are queried separately so each side
        keeps its own index. Returns nothing when no term looks like a digest,
        which is the case for every ordinary name search.
        """
        rom_predicates: list[ColumnElement[bool]] = []
        file_predicates: list[ColumnElement[bool]] = []

        for term in terms:
            rom_columns = ROM_HASH_COLUMNS_BY_DIGEST_LENGTH.get(len(term))
            if rom_columns is None or not HEX_DIGEST_REGEX.fullmatch(term):
                continue
            digest = term.lower()
            rom_predicates.extend(column == digest for column in rom_columns)
            file_predicates.extend(
                column == digest
                for column in ROM_FILE_HASH_COLUMNS_BY_DIGEST_LENGTH[len(term)]
            )

        if not rom_predicates:
            return []

        return [
            select(Rom.id).where(or_(*rom_predicates)),
            select(RomFile.rom_id.label("id")).where(or_(*file_predicates)),
        ]
