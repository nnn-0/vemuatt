import schedule
import time
import threading
from datetime import datetime, time as dt_time
import pytz
from enhanced_email_service import send_morning_absentee_alert, send_final_attendance_report
import logging

IST = pytz.timezone('Asia/Kolkata')

def should_send_email(hour, minute):
    now_ist = datetime.now(IST)
    return now_ist.hour == hour and now_ist.minute == minute

def get_email_schedule():
    try:
        from app import app
        from models import SystemSettings
        with app.app_context():
            mh = SystemSettings.get('morning_email_hour', '9')
            mm = SystemSettings.get('morning_email_minute', '23')
            eh = SystemSettings.get('evening_email_hour', '18')
            em = SystemSettings.get('evening_email_minute', '3')
            return [
                (int(mh), int(mm), 'morning'),
                (int(eh), int(em), 'evening')
            ]
    except Exception:
        return [
            (9, 23, 'morning'),
            (18, 3, 'evening')
        ]

def schedule_daily_email():
    sent_times = {}

    while True:
        now_ist = datetime.now(IST)
        current_date = now_ist.date()
        current_time = (now_ist.hour, now_ist.minute)

        if current_date not in sent_times:
            sent_times[current_date] = set()

        email_schedule = get_email_schedule()

        for hour, minute, email_type in email_schedule:
            if current_time == (hour, minute) and (hour, minute, email_type) not in sent_times[current_date]:
                time_str = f"{now_ist.hour:02d}:{now_ist.minute:02d}"
                logging.info(f"Sending {email_type} email at {now_ist.strftime('%Y-%m-%d')} {time_str} IST")

                success = False
                if email_type == 'morning':
                    success = send_morning_absentee_alert()
                elif email_type == 'evening':
                    success = send_final_attendance_report()

                if success:
                    sent_times[current_date].add((hour, minute, email_type))
                    logging.info(f"{email_type.title()} email sent successfully at {time_str}")
                else:
                    logging.error(f"Failed to send {email_type} email at {time_str}")

        if len(sent_times) > 7:
            oldest_date = min(sent_times.keys())
            del sent_times[oldest_date]

        time.sleep(60)

def start_scheduler():
    """Start the scheduler in a separate thread"""
    scheduler_thread = threading.Thread(target=schedule_daily_email, daemon=True)
    scheduler_thread.start()
    logging.info("Email scheduler started")

# Auto-start scheduler when module is imported
if __name__ != '__main__':
    start_scheduler()
