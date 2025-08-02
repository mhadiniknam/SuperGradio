from django.urls import path
from .views import GradioView

urlpatterns = [
    path('space/', GradioView.as_view(), name='gradio-space'),
]
