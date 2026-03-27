"""
ASGI config for houseprice_project project.
"""

import os
from django.core.asgi import get_asgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'houseprice_project.settings')
application = get_asgi_application()
