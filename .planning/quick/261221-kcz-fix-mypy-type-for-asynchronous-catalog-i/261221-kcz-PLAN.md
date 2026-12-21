---
quick_id: 261221-kcz
status: in_progress
---
# Fix mypy type for asynchronous catalog import shard payload

1. Narrow the decoded owned-staging shard payload to the required string map
   before handing it to the catalog importer.
2. Run the affected static type/lint check only, without adding or running tests.
3. Record the result in the quick summary and commit the focused correction.
