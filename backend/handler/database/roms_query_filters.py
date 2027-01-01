# mypy: disable-error-code="name-defined, attr-defined, var-annotated"
# ruff: noqa: F403, F405
from . import catalog_visibility
from .roms_shared import *
from .roms_shared import _create_metadata_id_case


class RomQueryFiltersMixin:
    @begin_session
    def filter_roms(
        self,
        query: Query,
        platform_ids: Sequence[int] | None = None,
        collection_id: int | None = None,
        virtual_collection_id: str | None = None,
        smart_collection_id: int | None = None,
        search_term: str | None = None,
        matched: bool | None = None,
        favorite: bool | None = None,
        duplicate: bool | None = None,
        last_played: bool | None = None,
        playable: bool | None = None,
        has_ra: bool | None = None,
        has_saves: bool | None = None,
        has_states: bool | None = None,
        missing: bool | None = None,
        verified: bool | None = None,
        has_soundtrack: bool | None = None,
        group_by_meta_id: bool = False,
        genres: Sequence[str] | None = None,
        themes: Sequence[str] | None = None,
        franchises: Sequence[str] | None = None,
        collections: Sequence[str] | None = None,
        companies: Sequence[str] | None = None,
        age_ratings: Sequence[str] | None = None,
        statuses: Sequence[str] | None = None,
        regions: Sequence[str] | None = None,
        languages: Sequence[str] | None = None,
        player_counts: Sequence[str] | None = None,
        metadata_providers: Sequence[str] | None = None,
        tags: Sequence[str] | None = None,
        # Logic operators for multi-value filters
        genres_logic: str = "any",
        themes_logic: str = "any",
        franchises_logic: str = "any",
        collections_logic: str = "any",
        companies_logic: str = "any",
        age_ratings_logic: str = "any",
        regions_logic: str = "any",
        languages_logic: str = "any",
        statuses_logic: str = "any",
        player_counts_logic: str = "any",
        metadata_providers_logic: str = "any",
        tags_logic: str = "any",
        user_id: int | None = None,
        updated_after: datetime | None = None,
        include_file_stats: bool = False,
        include_files: bool = False,
        include_related: bool = True,
        hidden_platform_ids: Sequence[int] | None = None,
        hidden_rom_ids: Sequence[int] | None = None,
        _physical: bool = False,
        session: Session = None,  # type: ignore
    ) -> Query[Rom]:
        from handler.scan_handler import MetadataSource

        # Callers that select bare columns (a membership subquery) pass
        # include_related=False: loader options can't apply without an entity.
        if include_related:
            if not _physical:
                query = catalog_visibility.apply_public_rom_loading(query)
            elif not catalog_visibility.public_catalog_is_unrestricted():
                query = query.execution_options(populate_existing=True)
            query = query.options(
                # Ensure platform is loaded for main ROM objects
                selectinload(Rom.platform),
                # Display properties for the current user (last_played)
                selectinload(Rom.rom_users).options(noload(RomUser.rom)),
                # Sort table by metadata (first_release_date)
                selectinload(Rom.metadatum).options(noload(RomMetadata.rom)),
                # Show sibling rom badges on cards
                selectinload(Rom.sibling_roms).options(
                    noload(Rom.platform), noload(Rom.metadatum)
                ),
                # Notes indicator on cards
                selectinload(Rom.notes),
            )

        # Only load files (and the RomFile.rom backref needed by `is_top_level` /
        # `file_name_for_download`) when the caller iterates them — e.g. the
        # feed endpoints. The gallery/list and filter-value paths serialize
        # SimpleRomSchema without files, so they skip this entirely.
        if include_files:
            query = query.options(
                selectinload(Rom.files).options(
                    joinedload(RomFile.rom).load_only(Rom.fs_path, Rom.fs_name)
                )
            )

        # Correlated subqueries and only undefer when the caller serializes the
        # gallery-card flags. Feeds and filter-value lookups don't need them.
        if include_file_stats:
            query = query.options(
                undefer(Rom.multi_file),
                undefer(Rom.top_level_file_count),
                undefer(Rom.has_soundtrack),
            )

        # Handle platform filtering - platform filtering always uses OR logic since ROMs belong to only one platform
        if platform_ids:
            query = self._filter_by_platform_ids(query, platform_ids)

        if collection_id:
            query = self._filter_by_collection_id(query, collection_id)

        if virtual_collection_id:
            query = self._filter_by_virtual_collection_id(
                query, session, virtual_collection_id
            )

        if smart_collection_id:
            query = self._filter_by_smart_collection_id(
                query, session, smart_collection_id, user_id
            )

        if search_term:
            query = self._filter_by_search_term(query, search_term)

        if matched is not None:
            query = self._filter_by_matched(query, value=matched)

        if favorite is not None:
            query = self._filter_by_favorite(
                query, session=session, value=favorite, user_id=user_id
            )

        if duplicate is not None:
            query = self._filter_by_duplicate(query, value=duplicate)

        if last_played is not None:
            query = self._filter_by_last_played(
                query, value=last_played, user_id=user_id
            )

        if playable is not None:
            query = self._filter_by_playable(query, value=playable)

        if has_ra is not None:
            query = self._filter_by_has_ra(query, value=has_ra)

        if has_saves is not None:
            query = self._filter_by_has_saves(query, value=has_saves, user_id=user_id)

        if has_states is not None:
            query = self._filter_by_has_states(query, value=has_states, user_id=user_id)

        if missing is not None:
            query = self._filter_by_missing_from_fs(query, value=missing)

        if verified is not None:
            query = self._filter_by_verified(query, value=verified)

        if has_soundtrack is not None:
            query = (
                query.filter(Rom.has_soundtrack)
                if has_soundtrack
                else query.filter(~Rom.has_soundtrack)
            )

        if updated_after:
            query = query.filter(Rom.updated_at > updated_after)

        # BEWARE YE WHO ENTERS HERE 💀
        if group_by_meta_id:
            # Convert NULL is_main_sibling to 0 (false) so it sorts after true values
            is_main_sibling_order = (
                func.coalesce(cast(RomUser.is_main_sibling, Integer), 0).desc()
                if user_id
                else literal(1)
            )

            # Create a subquery that identifies the primary ROM in each group
            # Priority order: is_main_sibling (desc), then by fs_name_no_ext (asc).
            # Materialize only the columns the dedup window needs (not all of
            # Rom, whose JSON metadata blobs make the derived table huge), and
            # drop the carried-over ORDER BY the window doesn't use.
            base_subquery = (
                query.order_by(None)
                .with_only_columns(  # type: ignore
                    Rom.id,
                    Rom.fs_name_no_ext,
                    Rom.platform_id,
                    Rom.igdb_id,
                    Rom.ss_id,
                    Rom.moby_id,
                    Rom.ra_id,
                    Rom.hasheous_id,
                    Rom.launchbox_id,
                    Rom.tgdb_id,
                    Rom.flashpoint_id,
                )
                .subquery()
            )
            # Only id and the row number flow downstream; the partition/order
            # inputs are read straight from base_subquery, so keeping them out of
            # this SELECT keeps the window's temp table narrow (carrying the wide
            # fs_name_no_ext through it spilled the sort to disk).
            group_subquery = (
                select(base_subquery.c.id)
                .select_from(base_subquery)
                .outerjoin(
                    RomUser,
                    and_(
                        base_subquery.c.id == RomUser.rom_id, RomUser.user_id == user_id
                    ),
                )
                .add_columns(
                    func.row_number()
                    .over(
                        partition_by=func.coalesce(
                            _create_metadata_id_case(
                                MetadataSource.IGDB,
                                base_subquery.c.igdb_id,
                                base_subquery.c.platform_id,
                            ),
                            _create_metadata_id_case(
                                MetadataSource.SS,
                                base_subquery.c.ss_id,
                                base_subquery.c.platform_id,
                            ),
                            _create_metadata_id_case(
                                MetadataSource.MOBY,
                                base_subquery.c.moby_id,
                                base_subquery.c.platform_id,
                            ),
                            _create_metadata_id_case(
                                MetadataSource.RA,
                                base_subquery.c.ra_id,
                                base_subquery.c.platform_id,
                            ),
                            _create_metadata_id_case(
                                MetadataSource.HASHEOUS,
                                base_subquery.c.hasheous_id,
                                base_subquery.c.platform_id,
                            ),
                            _create_metadata_id_case(
                                MetadataSource.LAUNCHBOX,
                                base_subquery.c.launchbox_id,
                                base_subquery.c.platform_id,
                            ),
                            _create_metadata_id_case(
                                MetadataSource.TGDB,
                                base_subquery.c.tgdb_id,
                                base_subquery.c.platform_id,
                            ),
                            _create_metadata_id_case(
                                MetadataSource.FLASHPOINT,
                                base_subquery.c.flashpoint_id,
                                base_subquery.c.platform_id,
                            ),
                            _create_metadata_id_case(
                                "romm",
                                base_subquery.c.id,
                                base_subquery.c.platform_id,
                            ),
                        ),
                        order_by=[
                            is_main_sibling_order,
                            base_subquery.c.fs_name_no_ext.asc(),
                        ],
                    )
                    .label("row_num"),
                )
                .subquery()
            )

            # Add a filter to the original query to only include the primary ROM from each group
            query = query.filter(
                Rom.id.in_(
                    session.query(group_subquery.c.id).filter(
                        group_subquery.c.row_num == 1
                    )
                )
            )

        # Optimize JOINs - only join tables when needed
        needs_metadata_join = any(
            [
                genres,
                themes,
                franchises,
                collections,
                companies,
                age_ratings,
                player_counts,
            ]
        )

        if needs_metadata_join:
            query = query.outerjoin(RomMetadata)

        # Apply metadata and rom-level filters efficiently
        filters_to_apply = [
            (genres, genres_logic, self._filter_by_genres),
            (themes, themes_logic, self._filter_by_themes),
            (franchises, franchises_logic, self._filter_by_franchises),
            (collections, collections_logic, self._filter_by_collections),
            (companies, companies_logic, self._filter_by_companies),
            (age_ratings, age_ratings_logic, self._filter_by_age_ratings),
            (regions, regions_logic, self._filter_by_regions),
            (languages, languages_logic, self._filter_by_languages),
            (player_counts, player_counts_logic, self._filter_by_player_counts),
            (
                metadata_providers,
                metadata_providers_logic,
                self._filter_by_metadata_providers,
            ),
            (tags, tags_logic, self._filter_by_tags),
        ]

        for values, logic, filter_func in filters_to_apply:
            if values:
                query = filter_func(
                    query,
                    session=session,
                    values=values,
                    match_all=(logic == "all"),
                    match_none=(logic == "none"),
                )

        # The RomUser table is already joined if user_id is set
        if statuses and user_id:
            query = self._filter_by_status(
                query,
                session=session,
                values=statuses,
                match_all=(statuses_logic == "all"),
                match_none=(statuses_logic == "none"),
            )
        elif user_id:
            query = query.filter(
                or_(RomUser.hidden.is_(False), RomUser.hidden.is_(None))
            )

        # Admin-driven visibility (opt-out): hide platforms/roms an admin has
        # hidden from this user/group. Orthogonal to the personal RomUser.hidden
        # toggle above. Empty sets (e.g. admins) skip filtering entirely.
        if hidden_platform_ids:
            query = query.filter(Rom.platform_id.not_in(hidden_platform_ids))
        if hidden_rom_ids:
            query = query.filter(Rom.id.not_in(hidden_rom_ids))

        return query

    @begin_session
    def get_roms_query(
        self,
        *,
        order_by: str = "",
        order_dir: str = "asc",
        search_term: str | None = None,
        user_id: int | None = None,
        _physical: bool = False,
        session: Session = None,  # type: ignore
    ) -> tuple[Query[Rom], Any]:
        query = self._join_rom_user(
            select(Rom).where(
                catalog_visibility.physical_catalog_predicate()
                if _physical
                else catalog_visibility.public_catalog_predicate()
            ),
            user_id,
        )

        if user_id and hasattr(RomUser, order_by) and not hasattr(Rom, order_by):
            order_attr = getattr(RomUser, order_by)
            query = query.filter(RomUser.user_id == user_id)
        elif hasattr(RomMetadata, order_by) and not hasattr(Rom, order_by):
            order_attr = getattr(RomMetadata, order_by)
            query = query.outerjoin(RomMetadata, RomMetadata.rom_id == Rom.id)
        elif hasattr(Rom, order_by):
            order_attr = getattr(Rom, order_by)
        else:
            order_attr = Rom.name

        # Use indexed `name_sort_key` to have fast access to names without
        # articles (the, a, an) and leading digits. The key is derived from
        # `name` at write time, or holds a custom override when one is set.
        if order_attr is Rom.name:
            order_attr = Rom.name_sort_key

        order_attr_column = order_attr

        if order_dir.lower() == "desc":
            order_attr = order_attr.desc()
        else:
            order_attr = order_attr.asc()

        relevance_clause = None
        if search_term and ROMM_DB_DRIVER in ("mariadb", "mysql"):
            relevance = self._build_fulltext_relevance(search_term)
            if relevance:
                relevance_clause = text(
                    "MATCH(roms.name, roms.fs_name) "
                    "AGAINST(:relevance IN BOOLEAN MODE) DESC"
                ).bindparams(relevance=relevance)

        if order_by:  # explicit sort wins, relevance breaks ties
            order_clauses = [order_attr]
            if relevance_clause is not None:
                order_clauses.append(relevance_clause)
        else:  # no sort selected: relevance leads, name is the tiebreaker
            order_clauses = [order_attr]
            if relevance_clause is not None:
                order_clauses.insert(0, relevance_clause)

        return query.order_by(*order_clauses), order_attr_column  # type: ignore
