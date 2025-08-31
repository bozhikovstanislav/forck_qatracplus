# from south.signals import post_migrate

import os
os.environ["DJANGO_SETTINGS_MODULE"] = "qatrack.settings"
from .celery import app as celery_app
__all__ = ('celery_app',)