"""URL routing for recruiter verification endpoints."""

from django.urls import path

from apps.recruiters.views import (
    DuplicateRecruiterClusterListView,
    RecruiterMeView,
    RecruiterNotificationListView,
    RecruiterRiskAssessmentView,
    VerificationRequestListCreateView,
    VerificationRequestReviewView,
)

urlpatterns = [
    path("me/", RecruiterMeView.as_view(), name="recruiters-me"),
    path("duplicates/", DuplicateRecruiterClusterListView.as_view(), name="recruiters-duplicates"),
    path("notifications/", RecruiterNotificationListView.as_view(), name="recruiters-notifications"),
    path("verification-requests/", VerificationRequestListCreateView.as_view(), name="recruiters-verification-requests"),
    path(
        "verification-requests/<uuid:request_id>/review/",
        VerificationRequestReviewView.as_view(),
        name="recruiters-verification-review",
    ),
    path("<uuid:recruiter_id>/risk/", RecruiterRiskAssessmentView.as_view(), name="recruiters-risk"),
]
