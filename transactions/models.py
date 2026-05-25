from django.db import models
from django.contrib.auth.models import User

class Profile(models.Model):
    user              = models.OneToOneField(User, on_delete=models.CASCADE)
    first_name        = models.CharField(max_length=100, blank=True, default='')
    last_name         = models.CharField(max_length=100, blank=True, default='')
    phone_number      = models.CharField(max_length=20,  blank=True, default='')
    address           = models.TextField(blank=True, default='')
    gender            = models.CharField(max_length=1,   blank=True, default='')
    birthdate         = models.DateField(null=True, blank=True)
    avatar            = models.ImageField(upload_to='avatars/', null=True, blank=True)
    saving_goal       = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    saving_goal_label = models.CharField(max_length=200, blank=True, default='')
    bank_accounts     = models.TextField(blank=True, default='[]')  # JSON string
    line_user_id      = models.CharField(max_length=100, blank=True, default='')
    is_line_connected = models.BooleanField(default=False)

    def __str__(self):
        return f"Profile: {self.user.username}"

class MonthlyDebt(models.Model):
    user          = models.ForeignKey(User, on_delete=models.CASCADE)
    title         = models.CharField(max_length=200)
    creditor      = models.CharField(max_length=200, blank=True, default='')
    total_amount  = models.DecimalField(max_digits=10, decimal_places=2)
    paid_amount   = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    installment_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)  # ← เพิ่ม
    due_date      = models.DateField()
    is_paid       = models.BooleanField(default=False)
    notify_line = models.BooleanField(default=True) 
    notify_days_before = models.IntegerField(default=3)

    @property
    def remaining(self):
        return self.total_amount - self.paid_amount

    def __str__(self):
        return f"{self.title} (ค้าง: {self.remaining})"

class Transaction(models.Model):
    TRANSACTION_TYPES = [('INCOME', 'รายรับ'), ('EXPENSE', 'รายจ่าย')]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    category = models.CharField(max_length=100)
    t_type = models.CharField(max_length=10, choices=TRANSACTION_TYPES, default='EXPENSE')
    source = models.CharField(max_length=50, default='WEB', blank=True)
    note = models.TextField(blank=True, null=True)
    recipient = models.CharField(max_length=255, blank=True, null=True)
    payment_method = models.CharField(max_length=50, default='CASH', blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    bank_or_card_name = models.CharField(max_length=100, blank=True, default='')
    reference_no      = models.CharField(max_length=100, blank=True, default='')

    @property
    def amount_display(self):
        return "{:,.2f}".format(self.amount)

    def __str__(self):
        return f"{self.category} | {self.amount_display}"