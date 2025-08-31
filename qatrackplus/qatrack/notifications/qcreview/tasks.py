import logging

from django.conf import settings
from django.utils import timezone

from celery import shared_task
from qatrack.notifications.models import QCReviewNotice
from qatrack.qatrack_core.email import send_email_to_users
from qatrack.qatrack_core.tasks import run_periodic_scheduler

logger = logging.getLogger('celery')


def run_review_notices():

    run_periodic_scheduler(
        QCReviewNotice,
        "run_review_notices",
        schedule_qcreview_notice,
        time_field="time",
        recurrence_field="recurrences",
    )

@shared_task
def schedule_qcreview_notice(notice, send_time):
    logger.info("Scheduling notification %s for %s" % (notice.pk, send_time))
    # schedule celery task to run at a future time
    result = send_qcreview_notice.apply_async(args=[notice.id], eta=send_time)
    logger.info("Celery task id for notification %s: %s" % (notice.pk, result.id))
    # Ако искаш да пазиш task id или schedule лог, го добави в твой модел (пример: FollowUpTask)
    return result



@shared_task
def send_qcreview_notice(notice_id):
    from qatrack.notifications.models import QCReviewNotice  # вътре за избягване на кръгови импорти

    notice = QCReviewNotice.objects.filter(id=notice_id).first()

    if not notice:
        logger.info("Send of QCReviewNotice %s requested, but no such QCReviewNotice exists" % notice_id)
        return

    if not notice.send_required():
        logger.info("Send of QCReviewNotice %s requested, but no QC to notify about" % notice_id)
        return

    recipients = notice.recipients.recipient_emails()
    if not recipients:
        logger.info("Send of QCReviewNotice %s requested, but no recipients" % notice_id)
        return

    try:
        send_email_to_users(
            recipients,
            "qcreview/email.html",
            context={'notice': notice},
            subject_template="qcreview/subject.txt",
            text_template="qcreview/email.txt",
        )
        logger.info("Sent QCReviewNotice %s at %s" % (notice_id, timezone.now()))
    except Exception:
        logger.exception(
            "Error sending email for QCReviewNotice %s at %s." % (notice_id, timezone.now())
        )
        fail_silently = getattr(settings, "EMAIL_FAIL_SILENTLY", True)
        if not fail_silently:
            raise
    finally:
        notice.last_sent = timezone.now()
        notice.save()