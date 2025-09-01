"""Recommendationsystem URL Configuration

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/3.1/topics/http/urls/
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
from django.urls import path
from . import index
##from . import UserDashboard
##from . import index
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', index.index, name="index"),
    path('about', index.about,),
    path('login', index.login, name="login"),
    path('register', index.register, name="register"),
    path('team', index.team),
    path('userdashboard', index.userdashboard, name="userdashboard"),
    path('run_arm', index.run_arm, name="run_arm"),
    path('visualize_insights', index.visualize_insights, name="visualize_insights"),
    path('upload_and_run', index.upload_and_run, name="upload_and_run"),
    path('comparison_analysis', index.comparison_analysis, name="comparison_analysis"),
    path('preprocess', index.preprocess, name="preprocess"),
    path('logout', index.logout)
    
]+ static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)\
+ static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

