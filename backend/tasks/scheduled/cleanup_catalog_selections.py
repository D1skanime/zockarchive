"""Run one bounded cleanup batch for abandoned community selections."""

from tasks.tasks import PeriodicTask, TaskType


class CleanupCatalogSelectionsTask(PeriodicTask):
    def __init__(self):
        super().__init__(
            title="Scheduled community selection cleanup",
            description="Expires unused selections without removing job history",
            task_type=TaskType.CLEANUP,
            enabled=True,
            manual_run=False,
            cron_string="* * * * *",
            func=(
                "tasks.scheduled.cleanup_catalog_selections."
                "cleanup_catalog_selections_task.run"
            ),
        )

    async def run(self) -> None:
        if not self.enabled:
            self.unschedule()
            return
        from handler.metadata_catalog.editorial_selection_cleanup import (
            cleanup_selection_batch,
        )

        cleanup_selection_batch()


cleanup_catalog_selections_task = CleanupCatalogSelectionsTask()
