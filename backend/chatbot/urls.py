from django.urls import path

from .views import ChatbotStreamView, ChatbotView

urlpatterns = [
    path("me/chatbot/", ChatbotView.as_view(), name="chatbot"),
    path("me/chatbot/stream/", ChatbotStreamView.as_view(), name="chatbot-stream"),
]
