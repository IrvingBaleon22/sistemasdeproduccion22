import os
import django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'sistema_almacen.settings')
django.setup()

from django.apps import apps
from django.contrib.auth.models import User
from django.contrib.contenttypes.models import ContentType
from django.contrib.admin.models import LogEntry

print("Deleting all user data...")

deleted_count = 0

for model in apps.get_models():
    if model._meta.app_label not in ['admin', 'auth', 'contenttypes', 'sessions']:
        try:
            count = model.objects.count()
            if count > 0:
                model.objects.all().delete()
                print(f"Deleted {count} records from {model._meta.app_label}.{model.__name__}")
                deleted_count += count
        except Exception as e:
            print(f"Error deleting {model._meta.app_label}.{model.__name__}: {e}")

print(f"\nCompleted. Total deleted: {deleted_count} records.")
print("Restart server after running.")
