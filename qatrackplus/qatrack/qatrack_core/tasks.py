from datetime import datetime
from functools import wraps
import logging
import os

from django.conf import settings
from django.db import ProgrammingError, connection
from django.utils import timezone
from django_celery_beat.models import PeriodicTask, IntervalSchedule, CrontabSchedule
from celery import current_app as celery_app
import json
from django.utils.timezone import make_aware
from qatrack.qatrack_core.utils import today_start_end

logger = logging.getLogger('celery')


def qatrack_task_wrapper(func):
    @wraps(func)
    def wrapped(*args, **kwargs):
        if os.name.lower() == "nt":
            try:
                connection.cursor()
            except ProgrammingError:
                connection.connect()
        return func(*args, **kwargs)
    return wrapped


def _table_exists(model):
    return model._meta.db_table in connection.introspection.table_names()

def _schedule_periodic_task_celery(task_path, task_name, interval_min=None, next_run=None, schedule_type='interval'):
    """
    Schedule or update a periodic Celery task.
    :param task_path: full dotted path to the Celery task (e.g. 'qatrack.notifications.tasks.my_task')
    :param task_name: name for identification (should be unique)
    :param interval_min: interval in minutes
    :param next_run: optional start datetime
    :param schedule_type: 'interval' (default), or 'crontab'
    """
    from django.utils import timezone

    if interval_min is None:
        interval_min = 15

    # Create or get interval schedule
    schedule, _ = IntervalSchedule.objects.get_or_create(
        every=interval_min,
        period=IntervalSchedule.MINUTES
    )

    # Optionally, set start time (enabled by default, can be adjusted)
    start_time = next_run or timezone.now()

    # Setup task kwargs if needed (empty or JSON string)
    kwargs = json.dumps({})  # Adjust if you want default arguments

    # Create or update the periodic task
    periodic_task, created = PeriodicTask.objects.update_or_create(
        name=task_name,
        defaults={
            'task': task_path,
            'interval': schedule,
            'start_time': start_time,
            'kwargs': kwargs,
            'enabled': True,
        }
    )
    if created:
        logger.info(f"✅ Created Celery periodic task `{task_name}` (every {interval_min} min, first run {start_time})")
    else:
        logger.info(f"🔁 Updated Celery periodic task `{task_name}` (every {interval_min} min, next run {start_time})")

    return periodic_task

@qatrack_task_wrapper
def run_periodic_scheduler(model, log_name, handler, time_field="time", recurrence_field="recurrence"):
    """Check a model with a recurring schedule for instances that should be run in the next time period.

        model: the Django model to check,

        log_name: short description to include in log strings,

        handler: a function that will be called when an instance should be run
        in the current time period must accept an instance of model, and a
        datetime when the task should be scheduled for. The handler function
        should perform the actual scheduling of the task.

        time_field: The name of the field that holds what time the task should be run
        recurrence_field: The name of the field that holds the recurrence field
    """

    start_today, end_today = today_start_end()
    now = timezone.localtime(timezone.now()).replace(tzinfo=None)
    start_time, end_time = (now, now + timezone.timedelta(minutes=15))

    logger.info("Running %s task at %s for notices between %s and %s" % (log_name, now, start_time, end_time))

    # first narrow down notices to those supposed to run in this 15 minute block
    instances = model.objects.filter(
        **{
            "%s__gte" % time_field: start_time.strftime("%H:%M"),
            "%s__lte" % time_field: end_time.strftime("%H:%M"),
        }
    )

    if settings.DEBUG:  # pragma: nocover
        instances = model.objects.all()

    # now look at recurrences occuring today and see if they should be sent now
    for instance in instances:

        # since our recurrence can only occur with a maximum frequency of 1 /
        # day, between will just return ~timezone.now() if the report is to be
        # sent today.  If we make reports available at a higher frequency this
        # check will need to be adjusted.
        # note: inc=True required to catch daily recurrences
        occurences = getattr(instance, recurrence_field).between(start_today, end_today, inc=True)
        logger.info(
            "Occurences for %s %s: %s (between %s & %s)" % (
                model._meta.model_name,
                instance.id,
                occurences,
                start_today,
                end_today,
            )
        )
        if occurences and start_time.time() <= getattr(instance, time_field) <= end_time.time():
            dt = datetime.combine(start_today, getattr(instance, time_field))
            send_time = make_aware(dt, timezone.get_current_timezone())
            handler(instance, send_time)
