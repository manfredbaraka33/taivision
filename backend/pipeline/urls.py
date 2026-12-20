from django.urls import path

from .document_views import DocumentTablesView
from .paste_views import PasteDetectView, PasteSaveView
from .views import (ConfirmView, DatasetDetailView, DatasetExportView, DatasetListView,
                    LibraryView, PreviewView, SandboxRunView, UploadView)

urlpatterns = [
    path("datasets/", DatasetListView.as_view(), name="dataset-list"),
    path("datasets/upload/", UploadView.as_view(), name="dataset-upload"),
    path("datasets/paste/", PasteSaveView.as_view(), name="paste-save"),
    path("datasets/paste/detect/", PasteDetectView.as_view(), name="paste-detect"),
    path("datasets/document/tables/", DocumentTablesView.as_view(), name="document-tables"),
    path("datasets/<int:pk>/", DatasetDetailView.as_view(), name="dataset-detail"),
    path("datasets/<int:pk>/preview/", PreviewView.as_view(), name="dataset-preview"),
    path("datasets/<int:pk>/confirm/", ConfirmView.as_view(), name="dataset-confirm"),
    path("datasets/<int:pk>/export/<str:version>/<str:fmt>/", DatasetExportView.as_view(), name="dataset-export"),
    path("library/", LibraryView.as_view(), name="library"),
    path("sandbox/run/", SandboxRunView.as_view(), name="sandbox-run"),
]