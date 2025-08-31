from django.apps import AppConfig
from django.db.models.signals import post_migrate
from django.utils import timezone


def do_scheduling(sender, **kwargs):
    from django_celery_beat.models import PeriodicTask, CrontabSchedule
    from django.utils import timezone
    schedule, created = CrontabSchedule.objects.get_or_create(
        minute='0',
        hour='4',
        day_of_week='*',
        day_of_month='*',
        month_of_year='*',
        timezone=str(timezone.get_current_timezone()),
    )
    PeriodicTask.objects.update_or_create(
        name="QATrack+ Autosave Cleaner",
        defaults={
            'task': 'qatrack.qa.tasks.clean_autosaves',  # целият python path до задачата
            'crontab': schedule,
            'args': '[]',  # ако няма аргументи
        }
    )

def rebuild_trees(sender, **kwargs):
    from qatrack.qa.models import Category
    Category.objects.rebuild()


class QAAppConfig(AppConfig):
    name = 'qatrack.qa'
    verbose_name = "QC"

    def ready(self):
        post_migrate.connect(do_scheduling, sender=self)
        post_migrate.connect(rebuild_trees, sender=self)
