from django.urls import path
from .views import GradioView, PredictView, ResultView, FileUploadView, BackendLogView

urlpatterns = [
    path('space/', GradioView.as_view(), name='get_space_details'),
    path('predict/', PredictView.as_view(), name='predict_endpoint'),
    path('result/<str:job_id>/', ResultView.as_view(), name='get_result'),
    path('upload/', FileUploadView.as_view(), name='file_upload'),
    path('logs/', BackendLogView.as_view(), name='get_backend_logs'),
]
