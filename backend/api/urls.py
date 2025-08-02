from django.urls import path
from .views import GradioView, PredictView

urlpatterns = [
    path('space/', GradioView.as_view(), name='get_space_details'),
    path('predict/', PredictView.as_view(), name='predict_endpoint'),
]
