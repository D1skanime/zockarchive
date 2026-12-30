"""Stable cursors for merged conflict sources."""

from sqlalchemy import and_, false, or_


def _after_conditions(
    column, identifier, source, after_time, after_source, after_id, descending
):
    date_cmp = column < after_time if descending else column > after_time
    source_before = source < after_source if descending else source > after_source
    tie = []
    if source_before:
        tie.append(column == after_time)
    elif source == after_source:
        id_cmp = identifier < after_id if descending else identifier > after_id
        tie.append(and_(column == after_time, id_cmp))
    return or_(date_cmp, *tie)


_PRIORITY = {"identity": 3, "evidence": 2, "contribution": 1}


def _apply_cursor(
    clauses,
    source,
    timestamp,
    identifier,
    after_time,
    after_source,
    after_id,
    descending,
    sort,
):
    if after_time is None:
        return
    if sort == "priority":
        if _PRIORITY[source] > _PRIORITY[after_source]:
            clauses.append(false())
            return
        if _PRIORITY[source] < _PRIORITY[after_source]:
            return
    clauses.append(
        _after_conditions(
            timestamp,
            identifier,
            source,
            after_time,
            after_source,
            after_id,
            descending,
        )
    )
