from celery import shared_task
from django.conf import settings
from django.utils import timezone
from datetime import timedelta
from qatrack.qa.models import AutoSave


@shared_task
def clean_autosaves():
    max_date = timezone.now() - timedelta(days=settings.AUTOSAVE_DAYS_TO_KEEP)
    AutoSave.objects.filter(modified__lte=max_date).delete()
