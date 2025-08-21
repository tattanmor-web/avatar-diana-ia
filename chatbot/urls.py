from django.urls import path
from . import views

urlpatterns = [
    path('', views.chat_view, name='chat_view'),
    path('embed/', views.avatar_embed_view, name='avatar_embed'),
    path('process_audio/', views.process_audio_view, name='process_audio'),
]