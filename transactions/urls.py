from django.urls import path, include
from django.contrib.auth import views as auth_views
from . import views

urlpatterns = [
    # --- หน้าหลักหลังเข้าสู่ระบบ  ---
    path('dashboard/', views.index, name='dashboard'),  # หน้าแดชบอร์ดหลักของมึง
    path('app/', views.index, name='index'),            # ป้องกันระบบเก่า Error

    # -- หน้าabout/ช่วยเหลือ/ติดต่อเรา ---
    path('about/', views.about_view, name='about'),

    # --- ระบบธุรกรรม (Transactions) ---
    path('add/', views.add_transaction, name='add_transaction'),
    path('history/', views.transaction_history, name='transaction_history'),
    path('monthly/', views.monthly_expenses, name='monthly_expenses'),
    path('average/', views.average_view, name='average_view'),
    path('average-calc/', views.average_view, name='calculation_average'),
    path('receipt/<int:transaction_id>/', views.expense_receipt, name='expense_receipt'),
    
    # --- ระบบวิเคราะห์ข้อมูล (Analytics) ---
    path('analytics/', views.analytics_view, name='analytics'),
    
    # --- ระบบ API (สำหรับ JavaScript / อัปเดตกราฟ) ---
    path('api/analytics/', views.analytics_data, name='analytics_data'),
    path('api/dashboard/', views.dashboard_data, name='dashboard_data'),
    path('transactions/snippet/', views.transaction_list_snippet, name='transaction_list_snippet'),

    # --- ระบบจัดการหนี้ (Debts) ---
    path('debts/', views.debt_list, name='debt_list'),
    path('debts/add/', views.add_debt, name='add_debt'),
    path('debts/pay/<int:debt_id>/', views.pay_debt, name='pay_debt'),
    path('debts/pay-installment/<int:debt_id>/', views.pay_installment, name='pay_installment'), 

    # --- คลังความรู้การเงิน ---
    path('knowledge/', views.knowledge_base, name='knowledge_base'),

    # --- ตั้งค่าและอื่นๆ ---
    path('settings/', views.settings_view, name='settings'),
    path('line/webhook/', views.line_webhook, name='line_webhook'),

    # --- ระบบยืนยันตัวตน (Authentication) ---
    path('accounts/login/', auth_views.LoginView.as_view(template_name='registration/login.html'), name='login'),
    path('accounts/logout/', auth_views.LogoutView.as_view(next_page='promo_landing'), name='logout'), 
    path('accounts/register/', views.register, name='register'),
    path('accounts/', include('django.contrib.auth.urls')), 
    path('accounts/password_reset/', auth_views.PasswordResetView.as_view(template_name='auth_custom/password_reset_form.html'), name='password_reset'),
    path('accounts/password_reset/done/', auth_views.PasswordResetDoneView.as_view(template_name='auth_custom/password_reset_done.html'), name='password_reset_done'),
    path('accounts/reset/<uidb64>/<token>/', auth_views.PasswordResetConfirmView.as_view(template_name='auth_custom/password_reset_confirm.html'), name='password_reset_confirm'),
    path('accounts/reset/done/', auth_views.PasswordResetCompleteView.as_view(template_name='auth_custom/password_reset_complete.html'), name='password_reset_complete'),
]