"""Match a selected file to the candidate containing that file."""

from pathlib import PurePosixPath


def candidate_matches_selection(candidate, selected):
    if selected is None or candidate.relative_path == selected:
        return True
    return candidate.kind == "grouped" and any(
        str(PurePosixPath(candidate.relative_path).parent / name) == selected
        for name in candidate.grouped_source_files
    )
