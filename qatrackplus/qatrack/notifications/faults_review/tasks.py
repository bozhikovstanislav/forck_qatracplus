import logging

from django.conf import settings
from django.utils import timezone

from celery import shared_task

from qatrack.notifications.fallwup.models import FollowUpTask
from qatrack.notifications.models import FaultsReviewNotice
from qatrack.qatrack_core.email import send_email_to_users
from qatrack.qatrack_core.tasks import run_periodic_scheduler

logger = logging.getLogger('celery')

@shared_task
def run_faults_review_notices():

    run_periodic_scheduler(
        FaultsReviewNotice,
        "run_faults_review_notices",
        schedule_faultsreview_notice,
        time_field="time",
        recurrence_field="recurrences",
    )

@shared_task
def schedule_faultsreview_notice(notice, send_time):
    logger.info("Scheduling Celery notification %s for %s", notice.pk, send_time)
    eta = send_time

    followup_task = FollowUpTask.objects.create(
        faults_review_notice=notice,
        next_run=send_time,
        task_type='faultsreview',
    )

    task = send_faultsreview_notice.apply_async(
        args=[notice.pk],
        eta=eta,
        kwargs={
            'task_name': f"Send notification {notice.pk} {send_time.isoformat()}",
            'followup_task_id': followup_task.id,
        }
    )
    followup_task.task_id = task.id
    followup_task.save()


@shared_task
def send_faultsreview_notice(notice_id, task_name="", followup_task_id=None):
    notice = FaultsReviewNotice.objects.filter(id=notice_id).first()
    followup_task = None
    if followup_task_id:
        followup_task = FollowUpTask.objects.filter(id=followup_task_id).first()

    if not notice:
        logger.info("Send of FaultsReviewNotice %s requested, but no such FaultsReviewNotice exists" % notice_id)
        return

    if not notice.send_required():
        logger.info("Send of FaultsReviewNotice %s requested, but no Faults to notify about" % notice_id)
        return

    recipients = notice.recipients.recipient_emails() if notice.recipients else []
    if not recipients:
        logger.info("Send of FaultsReviewNotice %s requested, but no recipients" % notice_id)
        return

    try:
        send_email_to_users(
            recipients,
            "faults_review/email.html",
            context={'notice': notice},
            subject_template="faults_review/subject.txt",
            text_template="faults_review/email.txt",
        )
        logger.info("Sent FaultsReviewNotice %s at %s" % (notice_id, timezone.now()))
        if followup_task:
            followup_task.delete()
    except Exception:
        logger.exception("Error sending email for FaultsReviewNotice %s at %s." % (notice_id, timezone.now()))
        if not getattr(settings, "EMAIL_FAIL_SILENTLY", True):
            raise
    finally:
        notice.last_sent = timezone.now()
        notice.save()