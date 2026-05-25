from django.contrib import admin
from .models import Profile, Transaction, MonthlyDebt

@admin.register(MonthlyDebt)
class MonthlyDebtAdmin(admin.ModelAdmin):
    list_display  = ['title', 'creditor', 'user', 'total_amount', 'paid_amount', 'remaining', 'is_paid', 'due_date']
    list_filter   = ['is_paid', 'user']
    search_fields = ['title', 'creditor', 'user__username']
    list_editable = ['paid_amount', 'is_paid']  # แก้ได้จากหน้าลิสต์เลย

@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display  = ['user', 'category', 'amount', 't_type', 'created_at']
    list_filter   = ['t_type', 'user']
    search_fields = ['category', 'user__username']

@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display  = ['user', 'phone_number', 'is_line_connected', 'line_user_id']
    search_fields = ['user__username']