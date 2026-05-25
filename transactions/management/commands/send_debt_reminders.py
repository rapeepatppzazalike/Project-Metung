from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import timedelta
from transactions.models import MonthlyDebt, Profile
from transactions.views import send_debt_reminder

class Command(BaseCommand):
    help = 'ส่ง LINE แจ้งเตือนหนี้ที่ใกล้ถึงกำหนด'

    def handle(self, *args, **kwargs):
        today = timezone.now().date()
        debts = MonthlyDebt.objects.filter(is_paid=False, notify_line=True)

        count = 0
        for debt in debts:
            days_left = (debt.due_date - today).days
            if 0 <= days_left <= debt.notify_days_before:
                try:
                    profile = debt.user.profile
                    send_debt_reminder(profile, debt)
                    count += 1
                except Exception as e:
                    self.stdout.write(f"Error {debt.id}: {e}")

        self.stdout.write(f"ส่งแจ้งเตือน {count} รายการ")