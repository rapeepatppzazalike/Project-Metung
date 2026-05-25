from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse, HttpResponse
from django.utils import timezone
from django.db.models import Sum, Avg
from datetime import datetime, timedelta
from django.conf import settings  
from django.http import HttpResponse, HttpResponseBadRequest
from django.views.decorators.csrf import csrf_exempt
from .forms import RegisterForm, TransactionForm, MonthlyDebtForm
import requests
from .models import Profile


from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth import views as auth_views
from django.contrib import messages

from .models import Transaction, MonthlyDebt
from .forms import TransactionForm
from django.apps import apps  # สำหรับดึง Profile แบบไดนามิก
from linebot import LineBotApi, WebhookHandler
from linebot.exceptions import InvalidSignatureError
from linebot.models import MessageEvent, TextMessage, TextSendMessage







# ตั้งค่า LINE Messaging API
line_bot_api = LineBotApi(settings.LINE_CHANNEL_ACCESS_TOKEN)
handler = WebhookHandler(settings.LINE_CHANNEL_SECRET)

# ------------------ ฟังก์ชันช่วย (Helper) ------------------


def promo_page(request):
    """
    หน้าโปรโมท/ต้อนรับ (Promo Landing Page) ตัวใหม่สำหรับหน้าแรกสุดของเว็บ
    """
    # ถ้าผู้ใช้ล็อกอินค้างไว้อยู่แล้ว ให้เตะไปหน้าแดชบอร์ดเลย ไม่ต้องดูหน้าโปรโมทซ้ำ
    if request.user.is_authenticated:
        return redirect('dashboard')  # หรือเปลี่ยนเป็นชื่อหน้าอื่นที่คุณตั้งไว้ เช่น 'home_page'
        
    # ถ้ายังไม่ได้ล็อกอิน ให้แสดงหน้าโปรโมทเว็บสวยๆ
    return render(request, 'transactions/promo.html')

def about_view(request):     
    """
    หน้า About/ช่วยเหลือ/ติดต่อเรา
    """
    return render(request, 'transactions/about.html')



def get_analytics_core_data(user):
    transactions = Transaction.objects.filter(user=user)
    
    # สรุปยอดพื้นฐาน
    total_inc = transactions.filter(t_type='INCOME').aggregate(Sum('amount'))['amount__sum'] or 0
    total_exp = transactions.filter(t_type='EXPENSE').aggregate(Sum('amount'))['amount__sum'] or 0
    balance = total_inc - total_exp
    
    # 2. คำนวณหมวดหมู่รายจ่าย + หา % ของแต่ละหมวดจากยอดรวมรายจ่ายทั้งหมด
    category_qs = (
        transactions.filter(t_type='EXPENSE')
        .values('category')
        .annotate(total=Sum('amount'))
        .order_by('-total')
    )
    category_data = []
    for item in category_qs:
        percentage = round((float(item['total']) / float(total_exp) * 100), 1) if total_exp > 0 else 0
        category_data.append({
            'category': item['category'],
            'total': float(item['total']),
            'percentage': percentage
        })

    # 3. ข้อมูลรายสัปดาห์ (กราฟเส้น)
    today = timezone.now().date()
    date_list = [today - timedelta(days=i) for i in range(6, -1, -1)]
    chart_labels = [d.strftime('%a') for d in date_list]
    income_series = []
    expense_series = []
    for d in date_list:
        inc = transactions.filter(t_type='INCOME', created_at__date=d).aggregate(Sum('amount'))['amount__sum'] or 0
        exp = transactions.filter(t_type='EXPENSE', created_at__date=d).aggregate(Sum('amount'))['amount__sum'] or 0
        income_series.append(float(inc))
        expense_series.append(float(exp))

    # 4. ข้อมูลรายเดือน (กราฟแท่ง - ย้อนหลัง 5 เดือน)
    month_labels = []
    month_income = []
    month_expense = []
    for i in range(4, -1, -1):
        first_day_of_month = (today.replace(day=1) - timedelta(days=i*30)).replace(day=1)
        month_labels.append(first_day_of_month.strftime('%b'))
        
        m_inc = transactions.filter(t_type='INCOME', created_at__month=first_day_of_month.month, created_at__year=first_day_of_month.year).aggregate(Sum('amount'))['amount__sum'] or 0
        m_exp = transactions.filter(t_type='EXPENSE', created_at__month=first_day_of_month.month, created_at__year=first_day_of_month.year).aggregate(Sum('amount'))['amount__sum'] or 0
        month_income.append(float(m_inc))
        month_expense.append(float(m_exp))

    saving_index = round(((total_inc - total_exp) / total_inc * 100), 2) if total_inc > 0 else 0

    return {
        'total_income': float(total_inc),
        'total_expense': float(total_exp),
        'balance': float(balance),
        'saving_index': saving_index,
        'category_data': category_data,
        'chart_labels': chart_labels,
        'income_series': income_series,
        'expense_series': expense_series,
        'month_labels': month_labels,
        'month_income': month_income,
        'month_expense': month_expense,
        'transactions': transactions.order_by('-created_at')[:5] # ลิสต์ตารางสรุปท้ายหน้า
    }

# หน้าหลัก & เพิ่มรายการ 

from django.db.models import Sum, Avg, Count
from django.utils import timezone
from django.shortcuts import render
from .models import Transaction
import calendar

def index(request):
    now = timezone.localtime(timezone.now())

    # ── BASE QUERYSET ──────────────────────────────
    if request.user.is_authenticated:
        base_qs = Transaction.objects.filter(user=request.user)
    else:
        base_qs = Transaction.objects.none()

    # ── FILTER BY TYPE ─────────────────────────────
    filter_type = request.GET.get('filter', 'monthly')  # ← เปลี่ยนจาก daily → monthly

    if filter_type == 'daily':
        qs = base_qs.filter(created_at__date=now.date())
    elif filter_type == 'yearly':
        qs = base_qs.filter(created_at__year=now.year)
    else:  # monthly (default)
        qs = base_qs.filter(
            created_at__month=now.month,
            created_at__year=now.year
        )

    # ── INCOME / EXPENSE ───────────────────────────
    total_income   = qs.filter(t_type='INCOME').aggregate(s=Sum('amount'))['s'] or 0
    total_expenses = qs.filter(t_type='EXPENSE').aggregate(s=Sum('amount'))['s'] or 0
    balance        = total_income - total_expenses

    # ── DAILY AVERAGE ──────────────────────────────
    days_passed  = now.day  # วันที่ผ่านมาในเดือนนั้นๆ
    daily_avg    = round(total_expenses / days_passed, 2) if days_passed > 0 else 0

    # ── LAST ENTRY ─────────────────────────────────
    last_tx         = base_qs.order_by('-created_at').first()
    last_entry_date = last_tx.created_at.strftime('%d %b') if last_tx else '—'

    # ── MONTH NAME ─────────────────────────────────
    month_name = now.strftime('%B')  

    # ── STATS BAR PCT ──────────────────────────────
    max_val         = max(total_income, total_expenses, 1)
    income_bar_pct  = round(total_income / max_val * 100)

    # ── PENDING ────────────────────────────────────
    # pending = รายจ่ายที่บันทึกวันนี้แต่ยังไม่ครบ (ปรับเงื่อนไขตาม model จริง)
    pending_qs      = qs.filter(t_type='EXPENSE')
    pending_count   = pending_qs.count()
    total_exp_count = qs.filter(t_type='EXPENSE').count()
    pending_bar_pct = round(pending_count / total_exp_count * 100) if total_exp_count > 0 else 0

    # ── FOOD ───────────────────────────────────────
    food_qs      = qs.filter(category__icontains='food', t_type='EXPENSE')
    food_expenses = food_qs.aggregate(s=Sum('amount'))['s'] or 0
    food_count   = food_qs.count()
    food_bar_pct = round(food_expenses / total_expenses * 100) if total_expenses > 0 else 0

    # ── RISK (สมมติ: ดูจากยอดสูง/กลาง/ต่ำ) ─────────
    risk_high = qs.filter(t_type='EXPENSE', amount__gte=5000).count()
    risk_mid  = qs.filter(t_type='EXPENSE', amount__gte=1000, amount__lt=5000).count()
    risk_low  = qs.filter(t_type='EXPENSE', amount__lt=1000).count()
    risk_count = risk_high + risk_mid + risk_low

    risk_high_pct = round(risk_high / risk_count * 100) if risk_count > 0 else 0
    risk_mid_pct  = round(risk_mid  / risk_count * 100) if risk_count > 0 else 0
    risk_low_pct  = round(risk_low  / risk_count * 100) if risk_count > 0 else 0

    # ── SAVING INDEX ───────────────────────────────
    saving_index = round(balance / total_income * 100) if total_income > 0 else 0
    saving_index = max(0, min(saving_index, 100))  # clamp 0–100

    # ── RISK BREAKDOWN (สำหรับ loop ใน template) ──
    risk = {
        'food':      {'pct': food_bar_pct,  'color': '#D4800A'},
        'transport': {'pct': 0,             'color': '#4A7C59'},
        'shopping':  {'pct': 0,             'color': '#4A7C59'},
        'phone':     {'pct': 0,             'color': '#4A7C59'},
        'debt':      {'pct': 0,             'color': '#4A7C59'},
    }

    #  TRANSACTION LIST
    transactions = base_qs.order_by('-created_at')[:10]

    # ─POST: บันทึกรายการใหม่
    if request.method == 'POST' and request.user.is_authenticated:
        from .forms import TransactionForm
        form = TransactionForm(request.POST)
        if form.is_valid():
            tx = form.save(commit=False)
            tx.user = request.user
            tx.save()
            from django.shortcuts import redirect
            return redirect('index')
    
    return render(request, 'transactions/index.html', {
        # transactions
        'transactions':     transactions,
        'filter_type':      filter_type,

        # score card
        'total_expenses':   total_expenses,
        'total_income':     total_income,
        'balance':          balance,
        'daily_avg':        daily_avg,
        'last_entry_date':  last_entry_date,
        'month_name':       month_name,

        # stat cards
        'income_bar_pct':   income_bar_pct,
        'pending_count':    pending_count,
        'pending_avg_days': 0.0,
        'pending_bar_pct':  pending_bar_pct,
        'food_expenses':    food_expenses,
        'food_count':       food_count,
        'food_bar_pct':     food_bar_pct,
        'risk_count':       risk_count,
        'risk_high':        risk_high,
        'risk_mid':         risk_mid,
        'risk_low':         risk_low,
        'risk_high_pct':    risk_high_pct,
        'risk_mid_pct':     risk_mid_pct,
        'risk_low_pct':     risk_low_pct,

        # right panel
        'risk':             risk,
        'saving_index':     saving_index,
    })

@login_required
def add_transaction(request):
    if request.method == "POST":
        t_type     = request.POST.get('t_type')
        raw_amount = request.POST.get('amount', '').replace(',', '')
        category   = request.POST.get('category')

        print(f"DEBUG: t_type={t_type}, amount={raw_amount}, cat={category}")

        if raw_amount and t_type:
            try:
                Transaction.objects.create(
                    user           = request.user,
                    t_type         = t_type,
                    amount         = raw_amount,
                    category       = category,
                    source         = request.POST.get('source', ''),
                    recipient      = request.POST.get('recipient', ''),
                    payment_method = request.POST.get('payment_method', ''),
                    note           = request.POST.get('note', ''),
                    # ไม่มี bank_or_card_name, reference_no, date → ลบออกหมด
                )
                messages.success(request, 'บันทึกรายการสำเร็จ!')
                return redirect('index')

            except Exception as e:
                print(f"ERROR: {e}")
                messages.error(request, f'บันทึกไม่ได้: {e}')
        else:
            messages.warning(request, 'กรุณากรอกจำนวนเงินและประเภทรายการ')

    return render(request, 'transactions/add.html')
#ระบบ Analytics 

@login_required
def analytics_view(request):
    data = get_analytics_core_data(request.user)
    return render(request, 'transactions/analytics.html', data)

@login_required
def analytics_data(request):
    data = get_analytics_core_data(request.user)
    return JsonResponse(data)

#ส่วนจัดการหนี้สิน 

@login_required
def debt_list(request):
    debts = MonthlyDebt.objects.filter(user=request.user)

    total_debt      = sum(d.total_amount for d in debts)
    total_remaining = sum(d.remaining    for d in debts)
    total_paid      = sum(d.paid_amount  for d in debts)

    return render(request, 'transactions/debt_list.html', {
        'debts':          debts,
        'total_debt':     total_debt,
        'total_remaining':total_remaining,
        'total_paid':     total_paid,
    })

@login_required
def pay_debt(request, debt_id):
    debt = get_object_or_404(MonthlyDebt, id=debt_id, user=request.user)
    
    if debt.remaining > 0:
        pay_amount = debt.installment_amount if debt.installment_amount > 0 else debt.remaining
        
        Transaction.objects.create(
            user     = request.user,
            category = f"ชำระหนี้: {debt.title}",
            amount   = pay_amount,
            t_type   = 'EXPENSE',
            source   = debt.creditor or 'WEB',
            note     = f"ชำระหนี้ให้ {debt.creditor} — งวด ฿{pay_amount:,.2f}",
        )
        
        debt.paid_amount += pay_amount
        
        # ปิดยอดอัตโนมัติเมื่อชำระครบ
        if debt.paid_amount >= debt.total_amount:
            debt.paid_amount = debt.total_amount
            debt.is_paid     = True
        
        debt.save()

        try:
            profile = request.user.profile
            if profile.line_user_id:
                line_bot_api.push_message(
                    profile.line_user_id,
                    TextSendMessage(
                        text=f"💳 ชำระหนี้งวดนี้แล้ว!\n"
                             f"รายการ: {debt.title}\n"
                             f"เจ้าหนี้: {debt.creditor or '—'}\n"
                             f"จ่ายงวดนี้: ฿{pay_amount:,.2f}\n"
                             f"คงเหลือ: ฿{debt.remaining:,.2f}\n"
                             f"{'✅ ปิดยอดครบแล้ว!' if debt.is_paid else '📅 ยังมียอดค้างอยู่นะ'}"
                    )
                )
        except Exception as e:
            print(f"LINE error: {e}")

    return redirect('debt_list')

# ข้อมูลอื่นๆ

@login_required
def monthly_expenses(request):
    now = timezone.now()
    # ดึง transactions ของเดือนปัจจุบัน
    transactions = Transaction.objects.filter(
        user=request.user, 
        created_at__month=now.month, 
        created_at__year=now.year
    )

    # รวมยอดรายจ่าย (Filter เฉพาะ EXPENSE)
    total_expense = transactions.filter(t_type='EXPENSE').aggregate(Sum('amount'))['amount__sum'] or 0
    
    # รวมยอดรายรับ (Filter เฉพาะ INCOME)
    total_income = transactions.filter(t_type='INCOME').aggregate(Sum('amount'))['amount__sum'] or 0

    return render(request, 'transactions/monthly.html', {
        'transactions': transactions.order_by('-created_at'),
        'total_expense': float(total_expense),
        'total_income': float(total_income),
        'balance': float(total_income - total_expense),
        'current_month': now.strftime('%B')
    })

def transaction_history(request):
    if not request.user.is_authenticated:
        return redirect('landing')

    transactions = Transaction.objects.filter(
        user=request.user
    ).order_by('-created_at')

    total_income  = transactions.filter(t_type='INCOME').aggregate(
        s=Sum('amount'))['s'] or 0
    total_expense = transactions.filter(t_type='EXPENSE').aggregate(
        s=Sum('amount'))['s'] or 0
    balance       = total_income - total_expense

    return render(request, 'transactions/history.html', {
        'transactions':  transactions,
        'total_income':  total_income,
        'total_expense': total_expense,
        'balance':       balance,
    })

def expense_receipt(request, transaction_id):
    t = get_object_or_404(Transaction, id=transaction_id)
    return render(request, 'transactions/receipt.html', {'t': t, 'today': timezone.now()})

def transaction_list_snippet(request):
    """ดึงลิสต์รายการ (ที่ทำหายไปตอนแรก)"""
    transactions = Transaction.objects.filter(user=request.user).order_by('-id')[:10]
    return render(request, 'transactions/partials/list.html', {'transactions': transactions})

def dashboard_data(request):
    return JsonResponse({"status": "ok"})

def register(request):
    if request.method == 'POST':
        form = RegisterForm(request.POST) 
        if form.is_valid():
            user = form.save()
            # สร้าง Profile รองรับ LINE และข้อมูลส่วนตัวอื่นๆ อัตโนมัติหลังจากสมัครเสร็จ
            from .models import Profile
            Profile.objects.get_or_create(user=user)
            
            return redirect('login')
    else:
        form = RegisterForm() 
        
    return render(request, 'registration/register.html', {'form': form})

@login_required(login_url='/th/login/')
def settings_view(request):
    Profile = apps.get_model('transactions', 'Profile')
    profile, created = Profile.objects.get_or_create(user=request.user)

    if request.method == 'POST':
        # ── ข้อมูลส่วนตัว ──
        profile.first_name   = request.POST.get('first_name', '').strip()
        profile.last_name    = request.POST.get('last_name', '').strip()
        profile.phone_number = request.POST.get('phone_number', '').strip()
        profile.address      = request.POST.get('address', '').strip()
        profile.gender       = request.POST.get('gender', '')

        # วันเกิด 
        birthdate = request.POST.get('birthdate', '').strip()
        if birthdate:
            from datetime import date
            try:
                profile.birthdate = date.fromisoformat(birthdate)
            except ValueError:
                profile.birthdate = None
        else:
            profile.birthdate = None

        # เป้าหมายการออม 
        profile.saving_goal_label = request.POST.get('saving_goal_label', '').strip()
        saving_goal = request.POST.get('saving_goal', '0').strip()
        try:
            profile.saving_goal = float(saving_goal) if saving_goal else 0
        except ValueError:
            profile.saving_goal = 0

        #บัญชีธนาคาร 
        bank_accounts = request.POST.get('bank_accounts', '[]').strip()
        try:
            import json
            json.loads(bank_accounts)  # validate ก่อน
            profile.bank_accounts = bank_accounts
        except (ValueError, Exception):
            profile.bank_accounts = '[]'

        #รูปโปรไฟล์
        if 'avatar' in request.FILES:
            profile.avatar = request.FILES['avatar']

        try:
            profile.save()
            messages.success(request, 'บันทึกข้อมูลเรียบร้อยแล้ว! 🎉')
        except Exception as e:
            messages.error(request, f'บันทึกไม่สำเร็จ: {e}')

        return redirect('settings')

    return render(request, 'transactions/settings.html', {
        'profile': profile,
        'user':    request.user,
        'balance': 0,  # ← ดึงจาก Transaction จริงได้ข้างล่าง
    })


def your_dashboard_view(request):
    # ดึงข้อมูลทั้งหมดของผู้ใช้
    transactions = Transaction.objects.filter(user=request.user)
    
    # 1. คำนวณรายรับทั้งหมด
    total_income = transactions.filter(t_type='INCOME').aggregate(Sum('amount'))['amount__sum'] or 0
    
    # 2. คำนวณหมวดอาหาร
    food_qs = transactions.filter(category='อาหาร', t_type='EXPENSE') 
    food_expenses = food_qs.aggregate(Sum('amount'))['amount__sum'] or 0
    food_count = food_qs.count()

    # 3. คำนวณเปอร์เซ็นต์สำหรับแถบ
    total_expense = transactions.filter(t_type='EXPENSE').aggregate(Sum('amount'))['amount__sum'] or 0
    food_bar_pct = (food_expenses / total_expense * 100) if total_expense > 0 else 0

    context = {
        'total_income': total_income,
        'food_expenses': food_expenses, 
        'food_count': food_count,        
        'food_bar_pct': food_bar_pct,   
        # ... ตัวแปรอื่นๆ ...
    }
    return render(request, 'your_template.html', context)


@login_required
def average_view(request):
    filter_type = request.GET.get('filter', 'daily') # รับค่าจากปุ่ม Daily/Monthly/Yearly
    now = timezone.now()
    
    # ดึงเฉพาะ "รายจ่าย" ของ User คนนี้เท่านั้นมาคำนวณค่าเฉลี่ย
    user_expenses = Transaction.objects.filter(user=request.user, t_type='EXPENSE')
    
    if filter_type == 'daily':
        label = "ค่าเฉลี่ยรายวัน (จากทั้งหมด)"
        total = user_expenses.aggregate(Sum('amount'))['amount__sum'] or 0
        # นับจำนวนวันที่ "เคยจ่ายจริง"
        count = user_expenses.dates('created_at', 'day').count() or 1
        avg_value = float(total) / count
        
    elif filter_type == 'monthly':
        label = "ค่าเฉลี่ยรายเดือน"
        total = user_expenses.aggregate(Sum('amount'))['amount__sum'] or 0
        # นับจำนวนเดือนที่ "เคยจ่ายจริง"
        count = user_expenses.dates('created_at', 'month').count() or 1
        avg_value = float(total) / count
        
    else: # Yearly
        label = "ค่าเฉลี่ยรายปี"
        total = user_expenses.aggregate(Sum('amount'))['amount__sum'] or 0
        count = user_expenses.dates('created_at', 'year').count() or 1
        avg_value = float(total) / count

    return render(request, 'transactions/average.html', {
        'avg_value': round(avg_value, 2),
        'label': label,
        'filter_type': filter_type  
    })

def transaction_history(request):
    if not request.user.is_authenticated:
        return redirect('landing') 
    
    transactions = Transaction.objects.filter(
        user=request.user
    ).order_by('-created_at')
    total_income  = transactions.filter(t_type='INCOME').aggregate(s=Sum('amount'))['s'] or 0
    total_expense = transactions.filter(t_type='EXPENSE').aggregate(s=Sum('amount'))['s'] or 0
    balance       = total_income - total_expense

    return render(request, 'transactions/history.html', {
        'transactions':  transactions,
        'total_income':  total_income,   
        'total_expense': total_expense,  
        'balance':       balance,     
    })

@login_required(login_url='/th/login/')
def settings_view(request):
    if not request.user.is_authenticated:
        messages.error(request, "ต้องเข้าสู่ระบบก่อน!")
        return redirect('login')

    Profile = apps.get_model('transactions', 'Profile')
    profile, _ = Profile.objects.get_or_create(user=request.user)

    if request.method == 'POST':
        #ข้อมูลส่วนตัว
        profile.first_name        = request.POST.get('first_name', '').strip()
        profile.last_name         = request.POST.get('last_name', '').strip()
        profile.phone_number      = request.POST.get('phone_number', '').strip()
        profile.address           = request.POST.get('address', '').strip()
        profile.gender            = request.POST.get('gender', '')
        profile.saving_goal_label = request.POST.get('saving_goal_label', '').strip()

        #วันเกิด
        birthdate = request.POST.get('birthdate', '').strip()
        try:
            from datetime import date
            profile.birthdate = date.fromisoformat(birthdate) if birthdate else None
        except ValueError:
            profile.birthdate = None

        #เป้าหมายออม
        try:
            profile.saving_goal = float(request.POST.get('saving_goal', 0) or 0)
        except ValueError:
            profile.saving_goal = 0

        #บัญชีธนาคาร (JSON)
        import json
        bank_raw = request.POST.get('bank_accounts', '[]').strip()
        try:
            json.loads(bank_raw)
            profile.bank_accounts = bank_raw
        except (ValueError, Exception):
            profile.bank_accounts = '[]'

        #รูปโปรไฟล์
        if 'avatar' in request.FILES:
            profile.avatar = request.FILES['avatar']

        try:
            profile.save()
            messages.success(request, 'บันทึกข้อมูลเรียบร้อยแล้ว! 🎉')
        except Exception as e:
            messages.error(request, f'บันทึกไม่สำเร็จ: {e}')

        return redirect('settings')

    #คำนวณ balance
    from django.db.models import Sum
    qs      = Transaction.objects.filter(user=request.user)
    income  = qs.filter(t_type='INCOME').aggregate(s=Sum('amount'))['s'] or 0
    expense = qs.filter(t_type='EXPENSE').aggregate(s=Sum('amount'))['s'] or 0

    return render(request, 'transactions/settings.html', {
        'profile': profile,
        'user':    request.user,
        'balance': income - expense,
    })

@csrf_exempt
def line_webhook(request):
    signature = request.META.get('HTTP_X_LINE_SIGNATURE', '')
    body = request.body.decode('utf-8')

    try:
        handler.handle(body, signature)
    except InvalidSignatureError:
        return HttpResponseBadRequest()

    return HttpResponse("OK")

    pass

@handler.add(MessageEvent, message=TextMessage)
def handle_message(event):
    text = event.message.text.strip()
    line_user_id = event.source.user_id

    parts = text.split()
    if len(parts) >= 2 and parts[0].lower() == "connect":
        username = parts[1] # ดึง username ออกมา
        
        try:
            profile = Profile.objects.get(user__username__iexact=username)
            profile.line_user_id = line_user_id
            profile.is_line_connected = True
            profile.save()

            # 3. ตอบกลับยืนยัน
            line_bot_api.reply_message(
                event.reply_token,
                TextSendMessage(text=f"✅ เชื่อมต่อบัญชี '{username}' สำเร็จ!\nต่อไปนี้เราจะช่วยดูแลเรื่องเงินคุณเอง 💰")
            )
            
        except Profile.DoesNotExist:
            # กรณีหาไม่เจอ
            line_bot_api.reply_message(
                event.reply_token,
                TextSendMessage(text=f"❌ ไม่พบชื่อผู้ใช้ '{username}' ในระบบ\nกรุณาเช็กตัวสะกดให้ตรงกับในแอป")
            )
        except Exception as e:
            print(f"Error: {e}")


def save_transaction(request):
    if request.method == 'POST':
        # ดึงข้อมูลจากฟอร์ม
        amount = request.POST.get('amount')
        category = request.POST.get('category')
        
        # บันทึกเข้า SQL โดยผูกกับ user ที่ Login อยู่
        Transaction.objects.create(
            user=request.user,  #จุดสำคัญ: ระบุว่าใครเป็นเจ้าของข้อมูล
            amount=amount,
            category=category
        )
        return redirect('success_url')
    

@login_required
def dashboard(request):
    # 1. ดึงรายการธุรกรรมทั้งหมดของ User นี้
    user_transactions = Transaction.objects.filter(user=request.user).order_by('-created_at')

    # 2. คำนวณรายรับรวม (INCOME)
    total_income = user_transactions.filter(t_type='INCOME').aggregate(Sum('amount'))['amount__sum'] or 0
    
    # 3. คำนวณรายจ่ายรวม (EXPENSE)
    total_expense = user_transactions.filter(t_type='EXPENSE').aggregate(Sum('amount'))['amount__sum'] or 0

    # 4. คำนวณยอดคงเหลือ (Balance)
    balance = total_income - total_expense

    # 5. ดึงรายการหนี้ที่ยังจ่ายไม่ครบ (is_paid=False)
    pending_debts = MonthlyDebt.objects.filter(user=request.user, is_paid=False).order_by('due_date')

    # ส่งข้อมูลทั้งหมดเข้า Context
    context = {
        'transactions': user_transactions[:5],  # เอาแค่ 5 รายการล่าสุดมาโชว์ในหน้าแรก
        'total_income': "{:,.2f}".format(total_income),
        'total_expense': "{:,.2f}".format(total_expense),
        'balance': "{:,.2f}".format(balance),
        'pending_debts': pending_debts,
    }

    return render(request, 'dashboard.html', context)

# ฟังก์ชันหน้าแลนดิ้ง (สำหรับคนที่ยังไม่ Login)
def landing_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard') 
    
    return render(request, 'transactions/landing.html')



DEBT_EMOJI = {
    'car':      '🚗',
    'house':    '🏠',
    'card':     '💳',
    'phone':    '📱',
    'personal': '💰',
    'other':    '📦',
}

# ฟังก์ชันนี้จะถูกเรียกจาก Task Scheduler (เช่น Celery Beat) ทุกวันเพื่อตรวจสอบว่ามีหนี้รายการไหนถึงกำหนดบ้าง
def send_debt_reminder(profile, debt):
    """ส่ง LINE notify รายการหนี้ถึงกำหนด"""
    if not profile.line_user_id or not debt.notify_line:
        return
    emoji = DEBT_EMOJI.get(debt.debt_type, '💰')
    msg = (
        f"{emoji} แจ้งเตือนหนี้ถึงกำหนด\n"
        f"──────────────────\n"
        f"รายการ : {debt.title}\n"
        f"บริษัท : {debt.creditor or '—'}\n"
        f"ยอดคงเหลือ : ฿{debt.remaining:,.2f}\n"
        f"ครบกำหนด : {debt.due_date.strftime('%d/%m/%Y')}\n"
        f"──────────────────\n"
        f"กรุณาชำระก่อนวันที่ {debt.due_date.strftime('%d')} ของเดือนนี้🙏"
    )
    try:
        line_bot_api.push_message(
            profile.line_user_id,
            TextSendMessage(text=msg)
        )
    except Exception as e:
        print(f"LINE notify error: {e}")


def add_debt(request):
    if request.method == 'POST':
        form = MonthlyDebtForm(request.POST)
        if form.is_valid():
            debt = form.save(commit=False)
            debt.user = request.user
            debt.save()
            messages.success(request, 'เพิ่มรายการหนี้สำเร็จ!')
            return redirect('debt_list')
    else:
        form = MonthlyDebtForm()
    
    return render(request, 'transactions/add_debt.html', {'form': form})


def line_login(request):
    from django.http import HttpResponse
    return HttpResponse("หน้านี้กำลังอยู่ในระหว่างการพัฒนา")

def knowledge_base(request):
    return render(request, 'transactions/knowledge.html')

@login_required
def pay_installment(request, debt_id):
    debt = get_object_or_404(MonthlyDebt, id=debt_id, user=request.user)
    if not debt.is_paid and debt.installment_amount > 0:
        debt.paid_amount += debt.installment_amount
        if debt.paid_amount >= debt.total_amount:
            debt.paid_amount = debt.total_amount
            debt.is_paid = True
        debt.save()
        messages.success(request, f'ชำระงวด ฿{debt.installment_amount:,.2f} สำเร็จ!')
    return redirect('debt_list')