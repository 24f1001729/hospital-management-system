from celery import Celery
from celery.schedules import crontab
from backend.app import create_app

# Create Flask app context
flask_app = create_app()

def make_celery(app):
    celery = Celery(
        app.import_name,
    )
    celery.conf.broker_url = app.config["broker_url"]
    celery.conf.result_backend = app.config["result_backend"]

    celery.conf.update(app.config)

    # Make Celery tasks run inside Flask app context
    class ContextTask(celery.Task):
        def __call__(self, *args, **kwargs):
            with app.app_context():
                return self.run(*args, **kwargs)

    celery.Task = ContextTask
    return celery

celery = make_celery(flask_app)

# Celery Beat Schedule (Periodic Jobs)
celery.conf.timezone = "Asia/Kolkata"


celery.conf.beat_schedule = {
    "send-daily-reminders": {
        "task": "utils.celery_tasks.send_daily_reminders",
        # Every day at 8:00 AM
        "schedule": crontab(hour=8, minute=0),
    },
    # "send-monthly-doctor-reports": {
    #     "task": "utils.celery_tasks.send_monthly_doctor_reports",
    #     # 1st of every month at 9:00 AM
    #     "schedule": crontab(day_of_month=1, hour=9, minute=0),
    # },
}

celery.conf.beat_scheduler = "celery.beat.PersistentScheduler"
celery.conf.schedule_filename = "/home/tanisha/celerybeat-schedule"

from backend.utils import celery_tasks
