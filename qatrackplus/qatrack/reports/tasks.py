import logging

from django.conf import settings
from django.utils import timezone

from celery import shared_task

from qatrack.qatrack_core.email import send_email_to_users
from qatrack.qatrack_core.tasks import (
    qatrack_task_wrapper,
    run_periodic_scheduler,
)
from qatrack.reports.models import ReportSchedule
from qatrack.reports.reports import CONTENT_TYPES

logger = logging.getLogger('celery')


@qatrack_task_wrapper
def run_reports():
    """Should run every 15 minutes at HH:07:30, HH:22:30, HH:37:30, HH:52:30"""

    run_periodic_scheduler(
        ReportSchedule, "run_reports", schedule_report, time_field="time", recurrence_field="schedule"
    )

def schedule_report(s, send_time):
    logger.info("Scheduling report %s for %s", s.report_id, send_time)
    send_report.apply_async(
        args=[s.id],
        eta=send_time,   # кога да се изпълни
    )
@shared_task
def send_report(schedule_id):
    logger.info("Attempting Send of ReportSchedule %s", schedule_id)

    s = ReportSchedule.objects.filter(id=schedule_id).first()
    if s:
        recipients = s.recipients()
        if not recipients:
            logger.info("Send of ReportSchedule %s requested, but no recipients", schedule_id)
            return
    else:
        logger.info("Send of ReportSchedule %s requested, but no such ReportSchedule exists", schedule_id)
        return

    fname, attach = s.report.render(user=s.created_by)

    try:
        send_email_to_users(
            recipients,
            "reports/email.html",
            context={'report': s.report, "report_schedule": s},
            subject_template="reports/email_subject.txt",
            text_template="reports/email.txt",
            attachments=[(fname, attach, CONTENT_TYPES[s.report.report_format])],
        )
        logger.info("Sent ReportSchedule %s (report %s) at %s", schedule_id, s.report_id, timezone.now())
        # ТУК премахваш Schedule.objects.get(name=task_name).delete()
        # Celery не държи такава таблица, не е нужно изтриване!
    except Exception:
        logger.exception(
            "Error sending email for ReportSchedule %s (report %s) at %s.", schedule_id, s.report_id, timezone.now()
        )
        fail_silently = getattr(settings, "EMAIL_FAIL_SILENTLY", True)
        if not fail_silently:
            raise
    finally:
        s.last_sent = timezone.now()
        s.save()