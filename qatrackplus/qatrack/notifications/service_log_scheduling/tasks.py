import logging

from django.conf import settings
from django.utils import timezone
from celery import shared_task

from qatrack.notifications.fallwup.models import FollowUpTask
from qatrack.notifications.models import ServiceEventSchedulingNotice
from qatrack.qatrack_core.email import send_email_to_users
from qatrack.qatrack_core.tasks import run_periodic_scheduler

logger = logging.getLogger('celery')


def run_scheduling_notices():

    run_periodic_scheduler(
        ServiceEventSchedulingNotice,
        "run_service_log_scheduling_notices",
        schedule_service_event_scheduling_notice,
        time_field="time",
        recurrence_field="recurrences",
    )
def schedule_service_event_scheduling_notice(notice, send_time):
    logger.info("Service Event Scheduling notification %s for %s" % (notice.pk, send_time))
    # Можеш да си направиш име за trace/debug
    task_name = f"Send service event scheduling notification {notice.pk} {send_time.isoformat()}"

    # Създаване на Celery задача със закъснение (eta)
    task = send_scheduling_notice.apply_async(
        args=[notice.pk],
        eta=send_time,
        kwargs={'task_name': task_name}
    )

    # Създай FollowUpTask за tracking
    FollowUpTask.objects.create(
        service_event_scheduling_notice=notice,
        task_id=task.id,
        next_run=send_time,
        task_type='serviceeventscheduling',  # сложи това като value в TASK_TYPE_CHOICES
    )

@shared_task
def send_scheduling_notice(notice_id, task_name="", followup_task_id=None):
    notice = ServiceEventSchedulingNotice.objects.filter(id=notice_id).first()
    followup_task = None
    if followup_task_id:
        try:
            followup_task = FollowUpTask.objects.get(id=followup_task_id)
        except FollowUpTask.DoesNotExist:
            followup_task = None

    if notice:
        if not notice.send_required():
            logger.info("Send of ServiceEventSchedulingNotice %s requested, but no Service Event Schedules to notify about" % notice_id)
            return

        recipients = notice.recipients.recipient_emails()
        if not recipients:
            logger.info("Send of ServiceEventSchedulingNotice %s requested, but no recipients" % notice_id)
            return
    else:
        logger.info("Send of ServiceEventSchedulingNotice %s requested, but no such ServiceEventSchedulingNotice exists" % notice_id)
        return

    try:
        send_email_to_users(
            recipients,
            "service_log_scheduling/email.html",
            context={'notice': notice},
            subject_template="service_log_scheduling/subject.txt",
            text_template="service_log_scheduling/email.txt",
        )
        logger.info("Sent ServiceEventSchedulingNotice %s at %s" % (notice_id, timezone.now()))
        # >>>> ЕТО ТУК <<<<
        if followup_task:
            followup_task.delete()
    except Exception:
        logger.exception(
            "Error sending email for ServiceEventSchedulingNotice %s at %s." % (notice_id, timezone.now())
        )
        fail_silently = getattr(settings, "EMAIL_FAIL_SILENTLY", True)
        if not fail_silently:
            raise
    finally:
        notice.last_sent = timezone.now()
        notice.save()
