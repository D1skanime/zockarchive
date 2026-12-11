# mypy: disable-error-code="name-defined, attr-defined, var-annotated"
# ruff: noqa: F403, F405
from .roms_shared import *


class RomQuerySearchMixin:
    def _filter_by_search_term(self, query: Query, search_term: str):
        terms = [term.strip() for term in search_term.split("|")]
        terms = [term for term in terms if term]
        if not terms:
            return query

        name_conditions = self._build_name_conditions(terms)
        hash_selects = self._build_hash_selects(terms)
        if not hash_selects:
            return query.filter(or_(*name_conditions))

        # OR-ing the hash columns onto the name conditions would cost the
        # full-text index its only chance to drive the query, scanning `roms`
        # end to end. Resolving each side through its own index and unioning
        # the ids searches both without giving up either index.
        matches = union(
            select(Rom.id).where(or_(*name_conditions)), *hash_selects
        ).subquery()
        return query.filter(Rom.id.in_(select(matches.c.id)))

    def _filter_by_matched(self, query: Query, value: bool) -> Query:
        """Filter based on whether the rom is matched to a metadata provider.

        Args:
            value: True for matched ROMs, False for unmatched ROMs
        """
        predicate = or_(
            Rom.igdb_id.isnot(None),
            Rom.moby_id.isnot(None),
            Rom.ss_id.isnot(None),
            Rom.ra_id.isnot(None),
            Rom.launchbox_id.isnot(None),
            Rom.hasheous_id.isnot(None),
            Rom.tgdb_id.isnot(None),
            Rom.flashpoint_id.isnot(None),
        )
        if not value:
            predicate = not_(predicate)
        return query.filter(predicate)

    def _filter_by_favorite(
        self, query: Query, session: Session, value: bool, user_id: int | None
    ) -> Query:
        """Filter based on whether the rom is in the user's favorites collection."""
        if not user_id:
            return query

        # An empty (or missing) favorites collection needs no special case: the
        # subquery yields no rows, so IN matches nothing and NOT IN matches all.
        favorites = (
            select(CollectionRom.rom_id)
            .join(Collection, Collection.id == CollectionRom.collection_id)
            .where(Collection.is_favorite, Collection.user_id == user_id)
        )
        predicate = Rom.id.in_(favorites)
        if not value:
            predicate = not_(predicate)
        return query.filter(predicate)

    def _filter_by_duplicate(self, query: Query, value: bool) -> Query:
        """Filter based on whether the rom has duplicates."""
        predicate = Rom.sibling_roms.any()
        if not value:
            predicate = not_(predicate)
        return query.filter(predicate)

    def _filter_by_playable(self, query: Query, value: bool) -> Query:
        """Filter based on whether the rom is playable on supported platforms."""
        predicate = or_(
            Platform.slug.in_(EJS_SUPPORTED_PLATFORMS),
            Platform.slug.in_(RUFFLE_SUPPORTED_PLATFORMS),
        )
        if not value:
            predicate = not_(predicate)
        return query.join(Platform).filter(predicate)

    def _filter_by_last_played(
        self, query: Query, value: bool, user_id: int | None = None
    ) -> Query:
        """Filter based on whether the rom has a last played value for the user."""
        if not user_id:
            return query

        has_last_played = (
            RomUser.last_played.is_(None)
            if not value
            else RomUser.last_played.isnot(None)
        )
        return query.filter(has_last_played)

    def _filter_by_has_ra(self, query: Query, value: bool) -> Query:
        predicate = Rom.ra_id.isnot(None)
        if not value:
            predicate = not_(predicate)
        return query.filter(predicate)

    def _filter_by_has_saves(
        self, query: Query, value: bool, user_id: int | None = None
    ) -> Query:
        """Filter based on whether the rom has saves visible to the current
        user: their own plus other users' public (community) saves."""
        if not user_id:
            return query
        predicate = Rom.saves.any(or_(Save.user_id == user_id, Save.is_public))
        if not value:
            predicate = not_(predicate)
        return query.filter(predicate)

    def _filter_by_has_states(
        self, query: Query, value: bool, user_id: int | None = None
    ) -> Query:
        """Filter based on whether the rom has save states visible to the
        current user: their own plus other users' public (community) states."""
        if not user_id:
            return query
        predicate = Rom.states.any(or_(State.user_id == user_id, State.is_public))
        if not value:
            predicate = not_(predicate)
        return query.filter(predicate)

    def _filter_by_missing_from_fs(self, query: Query, value: bool) -> Query:
        # The column is NOT NULL, so equality matches the same rows as the
        # `IS [NOT] FALSE` form. MariaDB only treats the equality as indexable
        # though, and this filter backs the Missing tab's whole-library scan.
        return query.filter(Rom.missing_from_fs == (true() if value else false()))

    def _filter_by_verified(self, query: Query, value: bool) -> Query:
        keys_to_check = [
            "tosec_match",
            "mame_arcade_match",
            "mame_mess_match",
            "nointro_match",
            "redump_match",
            "mame_redump_match",
            "whdload_match",
            "ra_match",
            "fbneo_match",
            "puredos_match",
        ]

        # A key absent from `hasheous_metadata` (rows stored before it existed, or
        # rows with no Hasheous match at all) extracts as NULL, and NULL poisons
        # both the OR and its negation, so the unverified side would drop those
        # rows. The JSON path below folds a missing key into false on its own;
        # `->>` does not, hence the coalesce.
        if ROMM_DB_DRIVER == "postgresql":
            conditions = " OR ".join(
                f"COALESCE((hasheous_metadata->>'{key}')::boolean, false)"
                for key in keys_to_check
            )
            predicate = text(f"({conditions})")
            if not value:
                predicate = text(f"NOT ({conditions})")
            return query.filter(predicate)
        else:
            predicate = or_(
                *(Rom.hasheous_metadata[key].as_boolean() for key in keys_to_check)
            )
            if not value:
                predicate = not_(predicate)
            return query.filter(predicate)

    def _filter_by_genres(
        self,
        query: Query,
        *,
        session: Session,
        values: Sequence[str],
        match_all: bool = False,
        match_none: bool = False,
    ) -> Query:
        op = json_array_contains_all if match_all else json_array_contains_any
        canonical = [value for value in values if value.startswith("igdb:")]
        legacy = [value for value in values if not value.startswith("igdb:")]
        conditions = []
        if canonical:
            conditions.append(
                op(Rom.igdb_metadata["genre_ids"], canonical, session=session)
            )
        if legacy:
            conditions.append(op(RomMetadata.genres, legacy, session=session))
        condition = or_(*conditions) if conditions else false()
        return query.filter(~condition) if match_none else query.filter(condition)

    def _filter_by_themes(
        self,
        query: Query,
        *,
        session: Session,
        values: Sequence[str],
        match_all: bool = False,
        match_none: bool = False,
    ) -> Query:
        op = json_array_contains_all if match_all else json_array_contains_any
        canonical = [value for value in values if value.startswith("igdb:")]
        legacy = [value for value in values if not value.startswith("igdb:")]
        conditions = []
        if canonical:
            conditions.append(
                op(Rom.igdb_metadata["theme_ids"], canonical, session=session)
            )
        if legacy:
            conditions.append(op(RomMetadata.themes, legacy, session=session))
        condition = or_(*conditions) if conditions else false()
        return query.filter(~condition) if match_none else query.filter(condition)

    def _filter_by_franchises(
        self,
        query: Query,
        *,
        session: Session,
        values: Sequence[str],
        match_all: bool = False,
        match_none: bool = False,
    ) -> Query:
        op = json_array_contains_all if match_all else json_array_contains_any
        condition = op(RomMetadata.franchises, values, session=session)
        return query.filter(~condition) if match_none else query.filter(condition)

    def _filter_by_collections(
        self,
        query: Query,
        *,
        session: Session,
        values: Sequence[str],
        match_all: bool = False,
        match_none: bool = False,
    ) -> Query:
        op = json_array_contains_all if match_all else json_array_contains_any
        condition = op(RomMetadata.collections, values, session=session)
        return query.filter(~condition) if match_none else query.filter(condition)

    def _filter_by_companies(
        self,
        query: Query,
        *,
        session: Session,
        values: Sequence[str],
        match_all: bool = False,
        match_none: bool = False,
    ) -> Query:
        op = json_array_contains_all if match_all else json_array_contains_any
        condition = op(RomMetadata.companies, values, session=session)
        return query.filter(~condition) if match_none else query.filter(condition)

    def _filter_by_age_ratings(
        self,
        query: Query,
        *,
        session: Session,
        values: Sequence[str],
        match_all: bool = False,
        match_none: bool = False,
    ) -> Query:
        op = json_array_contains_all if match_all else json_array_contains_any
        condition = op(RomMetadata.age_ratings, values, session=session)
        return query.filter(~condition) if match_none else query.filter(condition)

    def _filter_by_status(
        self,
        query: Query,
        *,
        session: Session,
        values: Sequence[str],
        match_all: bool = False,
        match_none: bool = False,
    ):
        if not values:
            return query

        status_filters = []
        for selected_status in values:
            if selected_status == "now_playing":
                status_filters.append(RomUser.now_playing.is_(True))
            elif selected_status == "backlogged":
                status_filters.append(RomUser.backlogged.is_(True))
            elif selected_status == "hidden":
                status_filters.append(RomUser.hidden.is_(True))
            else:
                status_filters.append(RomUser.status == selected_status)

        comb = and_ if match_all else or_
        condition = comb(*status_filters)

        # Apply negation if match_none, otherwise apply condition
        query = query.filter(~condition) if match_none else query.filter(condition)

        # Don't apply the hidden filter is hidden is set
        if "hidden" in values:
            return query

        return query.filter(or_(RomUser.hidden.is_(False), RomUser.hidden.is_(None)))

    def _filter_by_regions(
        self,
        query: Query,
        *,
        session: Session,
        values: Sequence[str],
        match_all: bool = False,
        match_none: bool = False,
    ) -> Query:
        op = json_array_contains_all if match_all else json_array_contains_any
        condition = op(Rom.regions, values, session=session)
        return query.filter(~condition) if match_none else query.filter(condition)

    def _filter_by_languages(
        self,
        query: Query,
        *,
        session: Session,
        values: Sequence[str],
        match_all: bool = False,
        match_none: bool = False,
    ) -> Query:
        op = json_array_contains_all if match_all else json_array_contains_any
        condition = op(Rom.languages, values, session=session)
        return query.filter(~condition) if match_none else query.filter(condition)

    def _filter_by_tags(
        self,
        query: Query,
        *,
        session: Session,
        values: Sequence[str],
        match_all: bool = False,
        match_none: bool = False,
    ) -> Query:
        op = json_array_contains_all if match_all else json_array_contains_any
        condition = op(Rom.tags, values, session=session)
        return query.filter(~condition) if match_none else query.filter(condition)

    def _filter_by_player_counts(
        self,
        query: Query,
        *,
        session: Session,
        values: Sequence[str],
        match_all: bool = False,
        match_none: bool = False,
    ) -> Query:
        condition = RomMetadata.player_count.in_(values)
        if match_none:
            return query.filter(not_(condition))
        return query.filter(condition)

    def _filter_by_metadata_providers(
        self,
        query: Query,
        *,
        session: Session,
        values: Sequence[str],
        match_all: bool = False,
        match_none: bool = False,
    ) -> Query:
        """Filter on which metadata providers a ROM matched, keyed off each
        provider's id column on Rom.

        - "any":  matched at least one of the selected providers.
        - "all":  matched every selected provider.
        - "none": matched none of the selected providers.
        """
        columns = [
            METADATA_SOURCE_COLUMNS[value]
            for value in values
            if value in METADATA_SOURCE_COLUMNS
        ]
        # Unknown slugs (stale bookmark / hand-edited URL) leave nothing to
        # filter on; treat that as a no-op rather than an empty result set.
        if not columns:
            return query

        predicates = [column.isnot(None) for column in columns]
        if match_none:
            return query.filter(not_(or_(*predicates)))
        if match_all:
            return query.filter(and_(*predicates))
        return query.filter(or_(*predicates))
