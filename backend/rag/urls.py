from django.urls import path

from rag.views import ChatView, HealthView

urlpatterns = [
    path("health/", HealthView.as_view(), name="health"),
    path("chat/", ChatView.as_view(), name="chat"),
]
