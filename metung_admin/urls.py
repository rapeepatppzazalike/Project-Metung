"""
URL configuration for metung_admin project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/4.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, include
from django.conf.urls.i18n import i18n_patterns
from django.contrib.auth import views as auth_views
from transactions import views  # ดึงมาจากแอป transactions

# พาร์ทที่ไม่ต้องผ่านการแปลภาษา (ถ้ามี)
urlpatterns = [
    path('i18n/', include('django.conf.urls.i18n')),
]

# ครอบระบบภาษาสลับภาษา th/en ให้ถูกต้องและเป็นระเบียบ
urlpatterns += i18n_patterns(
    # 1. หน้าแรกสุดของเว็บ (http://127.0.0.1:8000/) ต้องวิ่งเข้าหน้าโปรโมทตัวใหม่เท่านั้น!
    path('', views.promo_page, name='promo_landing'),
    
    # 2. หน้า Login เพียวๆ
    path('login/', auth_views.LoginView.as_view(template_name='registration/login.html'), name='login'),
    
    # 3. หน้าจัดการระบบหลังบ้าน Admin
    path('admin/', admin.site.urls),
    
    # 4. ส่งพาร์ทที่เหลือทั้งหมดไปให้แอปย่อย (transactions/urls.py) จัดการต่อ
    path('', include('transactions.urls')), 
    
    prefix_default_language=True 
)