from django.urls import path

from .job_files import JobFileView
from .views import (AgentSettingsView, ChartImageView, ChatDetailView, ChatListView,
                    MessageCreateView, MessageExportView, StepDecisionView)

urlpatterns = [
    path("chats/", ChatListView.as_view(), name="chat-list"),
    path("chats/<int:pk>/", ChatDetailView.as_view(), name="chat-detail"),
    path("chats/<int:pk>/messages/", MessageCreateView.as_view(), name="chat-message"),
    path("chats/<int:pk>/steps/<int:step_id>/decision/", StepDecisionView.as_view(), name="step-decision"),
    path("agent/settings/", AgentSettingsView.as_view(), name="agent-settings"),
    path("charts/<str:name>/", ChartImageView.as_view(), name="chart-image"),
    path("jobs/<str:job>/files/<str:name>/", JobFileView.as_view(), name="job-file"),
    path("messages/<int:pk>/export/<str:fmt>/", MessageExportView.as_view(), name="message-export"),
]