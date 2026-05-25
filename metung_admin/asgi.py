"""
ASGI config for metung_admin project.

It exposes the ASGI callable as a module-level variable named ``application``.

For more information on this file, see
https://docs.djangoproject.com/en/4.2/howto/deployment/asgi/
"""

# ตัวอย่างการแก้ asgi.py เพื่อรองรับ WebSockets
import os
from django.core.asgi import get_asgi_application
from channels.routing import ProtocolTypeRouter, URLRouter
from channels.auth import AuthMiddlewareStack
# import routing จากแอปของมึง (ถ้าสร้างแล้ว)
# from transactions import routing 

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'metung_admin.settings')

application = ProtocolTypeRouter({
    "http": get_asgi_application(), # จัดการ Request ปกติ
    "websocket": AuthMiddlewareStack(
        URLRouter(
            # routing.websocket_urlpatterns
        )
    ),
})