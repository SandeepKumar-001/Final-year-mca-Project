from django.urls import path
from . import views
from .views import upload_note, my_notes, delete_note
from django.contrib.auth.views import LogoutView

urlpatterns = [
    path('', views.home, name='home'),
    path('accounts/register/', views.register, name='register'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('upload/', upload_note, name='upload_note'),
    path('my-notes/', my_notes, name='my_notes'),
    path('delete-note/<int:note_id>/', delete_note, name='delete_note'),
    path('summary/<int:note_id>/', views.summary_detail, name='summary_detail'),
    path('tts-test/', views.tts_test, name='tts_test'),
    path("take-quiz/", views.take_quiz, name="take_quiz"),
    path("start-quiz/<int:note_id>/", views.start_quiz, name="start_quiz"),
    path("quiz/<int:attempt_id>/", views.quiz_page, name="quiz_page"),
    path("submit-quiz/<int:attempt_id>/", views.submit_quiz, name="submit_quiz"),
    path("quiz-results/<int:attempt_id>/", views.quiz_results, name="quiz_results"),
    path("performance/", views.performance_report, name="performance_report"),
    path("logout/", LogoutView.as_view(next_page="login"), name="logout"),
    path('user_profile/', views.user_profile, name='user_profile'),
    path('change_password/', views.change_password, name='change_password'),
    path('user_preferences/', views.user_preferences, name='user_preferences'),
    path('delete-account/', views.delete_account, name='delete_account'),
    path('ai-chatbot/', views.ai_chatbot, name='ai_chatbot'),
    path('api/chatbot/', views.chatbot_api, name='chatbot_api'),
    path('api/clear-chat/', views.clear_chat_history, name='clear_chat_history'),
    path('test-chat/', views.test_chat, name='test_chat'),
    path('debug-chat/', views.debug_chat, name='debug_chat'),
    path('simple-chat-test/', views.simple_chat_test, name='simple_chat_test'),
    path('chat-status/', views.chat_status, name='chat_status'),
]
