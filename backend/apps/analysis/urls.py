"""URL routing for AI analysis endpoints."""

from django.urls import path

from apps.analysis.views import RealtimeScoreView, ScamTypologyView, ScoringConfigView

urlpatterns = [
    path("scam-typology/", ScamTypologyView.as_view(), name="analysis-scam-typology"),
    path("config/", ScoringConfigView.as_view(), name="analysis-scoring-config"),
    path("score/", RealtimeScoreView.as_view(), name="analysis-realtime-score"),
]
