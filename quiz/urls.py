from django.urls import path
from . import views

app_name = 'quiz'

urlpatterns = [
    path('',                                           views.index,                  name='index'),
    path('register/',                                  views.register_view,          name='register'),
    path('login/',                                     views.login_view,             name='login'),
    path('logout/',                                    views.logout_view,            name='logout'),
    path('quiz/<int:quiz_id>/',                        views.playground,             name='playground'),
    path('quiz/<int:quiz_id>/q/<int:q_index>/',        views.question_partial,       name='question_partial'),
    path('quiz/<int:quiz_id>/submit/<int:q_index>/',   views.submit_answer,          name='submit_answer'),
    path('quiz/<int:quiz_id>/score/',                  views.scoreboard,             name='scoreboard'),
    path('quiz/<int:quiz_id>/review/<int:q_pk>/',      views.review_question_partial,name='review_question'),
    path('practice/<slug:topic>/',                     views.practice_page,          name='practice_page'),
    path('practice/<slug:topic>/next/',                views.practice_next,          name='practice_next'),
    path('practice/<slug:topic>/check/',               views.practice_check,         name='practice_check'),
    path('practice/<slug:topic>/report/',              views.practice_report,        name='practice_report'),
    path('search/',                                    views.search_page,            name='search'),
    path('search/run/',                                views.search_run,             name='search_run'),
    path('progress/',                                  views.dashboard,              name='progress'),
    path('dashboard/',                                 views.dashboard,              name='dashboard'),
    path('progress/day/<str:day>/',                    views.my_day_view,            name='my_day'),
    path('parent/child/<int:child_id>/day/<str:day>/', views.child_day_view,         name='child_day'),
    path('progress/answer/<int:pk>/',                  views.answer_review_view,     name='answer_review'),
    path('prizes/',                                    views.prizes_view,            name='prizes'),
    path('profile/',                                   views.profile_view,           name='profile'),
    # Parent / guardian routes
    path('parent/',                                    views.parent_dashboard_view,  name='parent_dashboard'),
    path('parent/register/',                           views.parent_register_view,   name='parent_register'),
    path('parent/assign/',                             views.assign_topic_view,      name='assign_topic'),
    path('parent/create-child/',                      views.parent_create_child_view, name='parent_create_child'),
    path('parent/set-child-grade/',                   views.parent_set_child_grade_view, name='parent_set_child_grade'),
    path('parent/unassign/',                           views.unassign_topic_view,    name='unassign_topic'),
    path('parent/reset-child-password/',               views.parent_reset_child_password_view, name='parent_reset_child_password'),
    path('assignments/complete/',                      views.complete_assignment_view, name='complete_assignment'),
    path('parent/email/',                              views.parent_email_view,      name='parent_email'),
    path('parent/verify/<str:token>/',                 views.parent_verify_email_view, name='parent_verify_email'),
    path('account/delete/',                            views.delete_account_view,    name='delete_account'),
    path('privacy/',                                   views.legal_view,             name='legal'),
    path('confidentialite/',                           views.legal_view,             name='legal_fr'),
]
