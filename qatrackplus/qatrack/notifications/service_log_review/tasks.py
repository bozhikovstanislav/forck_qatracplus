import logging
from celery import shared_task
from django.conf import settings
from django.utils import timezone

from qatrack.notifications.fallwup.models import FollowUpTask
from qatrack.notifications.models import ServiceEventReviewNotice
from qatrack.qatrack_core.email import send_email_to_users
from qatrack.qatrack_core.tasks import run_periodic_scheduler


logger = logging.getLogger('celery')


def run_service_event_review_notices():

    run_periodic_scheduler(
        ServiceEventReviewNotice,
        "run_service_event_review_notices",
        schedule_serviceeventreview_notice,
        time_field="time",
        recurrence_field="recurrences",
    )
def schedule_serviceeventreview_notice(notice, send_time):
    from qatrack.notifications.service_log_review.tasks import send_serviceeventreview_notice

    logger.info("Scheduling Celery notification %s for %s", notice.pk, send_time)
    eta = send_time

    task = send_serviceeventreview_notice.apply_async(
        args=[notice.pk],
        eta=eta,
        kwargs={'task_name': f"Send notification {notice.pk} {send_time.isoformat()}"}
    )

    FollowUpTask.objects.create(
        service_event_review_notice=notice,
        task_id=task.id,
        next_run=send_time,
        task_type='serviceeventreview',
    )

@shared_task
def send_serviceeventreview_notice(notice_id, task_name="", followup_task_id=None):
    notice = ServiceEventReviewNotice.objects.filter(id=notice_id).first()
    followup_task = None
    if followup_task_id:
        try:
            followup_task = FollowUpTask.objects.get(id=followup_task_id)
        except FollowUpTask.DoesNotExist:
            followup_task = None
    if not notice:
        logger.info("ServiceEventReviewNotice %s not found.", notice_id)
        return
    if not notice.send_required():
        logger.info("Nothing to send for ServiceEventReviewNotice %s", notice_id)
        return

    recipients = notice.recipients.recipient_emails()
    if not recipients:
        logger.info("ServiceEventReviewNotice %s has no recipients.", notice_id)
        return

    try:
        send_email_to_users(
            recipients,
            "service_log_review/email.html",
            context={'notice': notice},
            subject_template="service_log_review/subject.txt",
            text_template="service_log_review/email.txt",
        )
        logger.info("Sent ServiceEventReviewNotice %s at %s", notice_id, timezone.now())
        if followup_task:
            followup_task.delete()
    except Exception:
        logger.exception("Error sending ServiceEventReviewNotice %s at %s.", notice_id, timezone.now())
        fail_silently = getattr(settings, "EMAIL_FAIL_SILENTLY", True)
        if not fail_silently:
            raise
    finally:
        notice.last_sent = timezone.now()
        notice.save()
