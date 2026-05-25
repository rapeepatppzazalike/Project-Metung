from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from .models import MonthlyDebt, Transaction


class RegisterForm(UserCreationForm):
    class Meta:
        model = User
        fields = ['username', 'email']
        labels = {
            'username': 'ชื่อผู้ใช้งาน (เอาไว้เข้าสู่ระบบ)',
            'email':    'อีเมล (ไว้ตามติดต่อหรือกู้รหัสผ่าน)',
        }
        error_messages = {
            'username': {
                'invalid':  "ขอชื่อที่มีแค่ตัวอักษร ตัวเลข และ @/./+/-/_ เท่านั้นนะ",
                'unique':   "ชื่อนี้มีคนใช้ไปแล้ว คุณมาช้าไป!",
                'required': "ลืมกรอกชื่อหรือเปล่า? ต้องกรอกนะ",
            },
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].help_text = 'ใช้ได้สูงสุด 150 ตัวอักษร'
        if 'password1' in self.fields:
            self.fields['password1'].label = "รหัสผ่าน"
            self.fields['password1'].help_text = (
                '<ul>'
                '<li>กรุณาอย่าตั้งรหัสให้เดาง่ายหรือคล้ายชื่อ/อีเมลตนเอง</li>'
                '<li>ขอรหัสผ่านยาวๆ อย่างน้อย 8 ตัวขึ้นไป</li>'
                '<li>รหัสนี้ง่ายเกินไป ใครๆ ก็ใช้กัน เปลี่ยนใหม่</li>'
                '<li>จะใช้แต่ตัวเลขอย่างเดียวไม่ได้นะ ต้องมีตัวอักษรด้วย</li>'
                '</ul>'
            )
        if 'password2' in self.fields:
            self.fields['password2'].label     = "ยืนยันรหัสผ่านอีกรอบ"
            self.fields['password2'].help_text = 'กรอกรหัสผ่านเดิมอีกครั้งเพื่อยืนยัน'


class MonthlyDebtForm(forms.ModelForm):
    class Meta:
        model  = MonthlyDebt
        fields = [
            'title',
            'total_amount',
            'paid_amount',
            'due_date',
        ]
        labels = {
            'title':        'ชื่อรายการหนี้',
            'total_amount': 'ยอดหนี้ทั้งหมด (฿)',
            'paid_amount':  'ชำระไปแล้ว (฿)',
            'due_date':     'กำหนดชำระ',
        }
        widgets = {
            'title': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'เช่น ผ่อนรถ Honda, ผ่อนบ้าน'
            }),
            'total_amount': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': '0.00', 'step': '0.01'
            }),
            'paid_amount': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': '0.00', 'step': '0.01'
            }),
            'due_date': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date'
            }),
        }

class TransactionForm(forms.ModelForm):
    class Meta:
        model  = Transaction
        fields = ['category', 'amount', 't_type', 'source', 'recipient', 'payment_method', 'note']
        labels = {
            'category':       'หมวดหมู่',
            'amount':         'จำนวนเงิน',
            't_type':         'ประเภทรายการ',
            'source':         'จ่ายจากไหน',
            'recipient':      'จ่ายให้ใคร',
            'payment_method': 'วิธีจ่าย',
            'note':           'จดกันลืม',
        }
        widgets = {
            'category':       forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'เช่น ค่ากาแฟ, เงินเดือน'}),
            'amount':         forms.NumberInput(attrs={'class': 'form-control', 'placeholder': '0.00'}),
            't_type':         forms.Select(attrs={'class': 'form-control'}),
            'source':         forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'เช่น เงินสด, บัญชีไทยพาณิชย์'}),
            'recipient':      forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'เช่น ร้านกาแฟ, นายสมชาย'}),
            'payment_method': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'เช่น โอน, สแกน QR, เงินสด'}),
            'note':           forms.Textarea(attrs={'class': 'form-control', 'placeholder': 'หมายเหตุเพิ่มเติม (ถ้ามี)', 'rows': 3}),
        }