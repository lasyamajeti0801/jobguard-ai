"""URL routing for recruiter verification endpoints."""

from django.urls import path

from apps.recruiters.views import RecruiterMeView

urlpatterns = [
    path("me/", RecruiterMeView.as_view(), name="recruiters-me"),
]
