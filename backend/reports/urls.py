from django.urls import path
from .views import (ReportDetailView, ReportExportView, ReportItemCreateView, ReportItemDetailView,
                    ReportListView, ReportReorderView)

urlpatterns = [
    path("reports/", ReportListView.as_view(), name="report-list"),
    path("reports/<int:pk>/", ReportDetailView.as_view(), name="report-detail"),
    path("reports/<int:pk>/items/", ReportItemCreateView.as_view(), name="report-item-create"),
    path("reports/<int:pk>/items/<int:item_id>/", ReportItemDetailView.as_view(), name="report-item"),
    path("reports/<int:pk>/reorder/", ReportReorderView.as_view(), name="report-reorder"),
    path("reports/<int:pk>/export/<str:fmt>/", ReportExportView.as_view(), name="report-export"),
]