import os
from qatrack.celery import Celery

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'qatrackplus.settings')

app = Celery('qatrackplus')
app.config_from_object('django.conf:settings', namespace='CELERY')
app.autodiscover_tasks()