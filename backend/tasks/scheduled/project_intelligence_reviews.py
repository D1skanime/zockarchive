"""Process durable review diagnostics outside the scan worker."""

from tasks.tasks import PeriodicTask, TaskType


class ProjectIntelligenceReviewsTask(PeriodicTask):
    def __init__(self):
        super().__init__(
            title="Project intelligence review cases",
            description="Projects a bounded batch of scan diagnostics",
            task_type=TaskType.GENERIC,
            enabled=True,
            manual_run=False,
            cron_string="* * * * *",
            func="tasks.scheduled.project_intelligence_reviews.project_intelligence_reviews_task.run",
        )

    async def run(self) -> None:
        if not self.enabled:
            self.unschedule()
            return
        from handler.metadata.learning.review_capture import project_pending_reviews
        from handler.metadata.learning.review_reconciliation import (
            compact_review_history,
            prune_projected_outbox,
            recover_failed_enqueues,
            refresh_authority_batch,
        )
        from handler.metadata.learning.review_selection_worker import (
            process_review_selection,
        )

        recover_failed_enqueues(limit=50)
        project_pending_reviews(limit=50)
        refresh_authority_batch(limit=50)
        compact_review_history(limit=200)
        prune_projected_outbox(limit=200)
        process_review_selection()


project_intelligence_reviews_task = ProjectIntelligenceReviewsTask()
