import logging

from django.conf import settings
from django.utils import timezone
from celery import shared_task

from qatrack.notifications.fallwup.models import FollowUpTask
from qatrack.notifications.models import QCSchedulingNotice
from qatrack.qatrack_core.email import send_email_to_users
from qatrack.qatrack_core.tasks import run_periodic_scheduler



logger = logging.getLogger('celery')

def run_scheduling_notices():

    run_periodic_scheduler(
        QCSchedulingNotice,
        "run_scheduling_notices",
        schedule_scheduling_notice,
        time_field="time",
        recurrence_field="recurrences",
    )


def schedule_scheduling_notice(notice, send_time):
    logger.info("Scheduling Celery scheduling notice %s for %s", notice.pk, send_time)
    task_name = f"Send scheduling notification {notice.pk} {send_time.isoformat()}"

    task = send_scheduling_notice.apply_async(
        args=[notice.pk],
        eta=send_time,
        kwargs={'task_name': task_name}
    )

    FollowUpTask.objects.create(
        scheduling_notice=notice,
        task_id=task.id,
        next_run=send_time,
        task_type='scheduling',
    )

@shared_task
def send_scheduling_notice(notice_id, task_name="", followup_task_id=None):
    notice = QCSchedulingNotice.objects.filter(id=notice_id).first()
    if not notice:
        logger.info(f"SchedulingNotice {notice_id} not found.")
        return

    recipients = notice.recipients.recipient_emails()
    if not recipients:
        logger.info(f"SchedulingNotice {notice_id} has no recipients.")
        return

    # Ето тук - ако не трябва да праща празни известия и няма съдържание:
    if not notice.send_empty:
        logger.info(f"SchedulingNotice {notice_id} is set not to send empty notifications.")
        return

    try:
        send_email_to_users(
            recipients,
            "qcscheduling/email.html",
            context={'notice': notice},
            subject_template="qcscheduling/subject.txt",
            text_template="qcscheduling/email.txt",
        )
        logger.info(f"Sent SchedulingNotice {notice_id} at {timezone.now()}")
        if followup_task_id:
            FollowUpTask.objects.filter(id=followup_task_id).delete()
    except Exception:
        logger.exception(f"Error sending SchedulingNotice {notice_id} at {timezone.now()}")

    finally:
        notice.last_sent = timezone.now()
        notice.save()