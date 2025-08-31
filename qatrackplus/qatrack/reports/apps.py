from django.apps import AppConfig
from django.db.models.signals import post_migrate


def do_scheduling(sender, **kwargs):
    from qatrack.qatrack_core.tasks import _schedule_periodic_task_celery

    _schedule_periodic_task_celery(
        "qatrack.reports.tasks.run_reports",
        "QATrack+ Report Sender",
    )


class ReportsConfig(AppConfig):

    name = 'qatrack.reports'

    def ready(self):
        post_migrate.connect(do_scheduling, sender=self)
