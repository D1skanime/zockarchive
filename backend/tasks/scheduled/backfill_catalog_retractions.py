"""Keep known withdrawal indexes progressing in small scheduled batches."""

from tasks.tasks import PeriodicTask, TaskType


class BackfillCatalogRetractionsTask(PeriodicTask):
    def __init__(self):
        super().__init__(
            title="Scheduled community withdrawal indexing",
            description="Indexes one bounded batch of recorded withdrawals",
            task_type=TaskType.GENERIC,
            enabled=True,
            manual_run=False,
            cron_string="* * * * *",
            func=(
                "tasks.scheduled.backfill_catalog_retractions."
                "backfill_catalog_retractions_task.run"
            ),
        )

    async def run(self) -> None:
        if not self.enabled:
            self.unschedule()
            return
        from handler.metadata_catalog.retraction_index_backfill import (
            progress_retraction_backfill,
        )

        progress_retraction_backfill()


backfill_catalog_retractions_task = BackfillCatalogRetractionsTask()
