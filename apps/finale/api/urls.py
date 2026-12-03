from django.urls import path

from . import views


app_name = "finale"

urlpatterns = [
    # FINALIST MANAGEMENT
    path(
        "finalists/",
        views.FinalistListView.as_view(),
        name="finalist-list",
    ),
    path(
        "finalists/qualify/<int:result_id>/",
        views.QualifyFinalistView.as_view(),
        name="qualify-finalist",
    ),
    path(
        "finalists/<int:finalist_id>/confirm/",
        views.ConfirmFinalistView.as_view(),
        name="confirm-finalist",
    ),

    # JUDGING CRITERIA
    path(
        "criteria/",
        views.JudgingCriterionListView.as_view(),
        name="criterion-list",
    ),

    # JUDGE ASSIGNMENTS
    path(
        "judges/assignments/",
        views.JudgeAssignmentListView.as_view(),
        name="judge-assignment-list",
    ),
    path(
        "judges/assign/",
        views.AssignJudgeView.as_view(),
        name="assign-judge",
    ),

    # JUDGING SCORES
    path(
        "scores/",
        views.JudgingScoreListView.as_view(),
        name="score-list",
    ),
    path(
        "scores/submit/",
        views.SubmitJudgingScoreView.as_view(),
        name="submit-score",
    ),

    # FINAL RANKINGS
    path(
        "rankings/",
        views.FinalRankingListView.as_view(),
        name="ranking-list",
    ),
    path(
        "rankings/calculate/<int:competition_id>/",
        views.CalculateRankingsView.as_view(),
        name="calculate-rankings",
    ),

    # WINNERS
    path(
        "winners/",
        views.WinnerListView.as_view(),
        name="winner-list",
    ),
    path(
        "winners/declare/",
        views.DeclareWinnerView.as_view(),
        name="declare-winner",
    ),

    # CERTIFICATES
    path(
        "certificates/",
        views.CertificateListView.as_view(),
        name="certificate-list",
    ),
    path(
        "certificates/issue/<int:winner_id>/",
        views.IssueCertificateView.as_view(),
        name="issue-certificate",
    ),
]