from django.urls import path
from . import views
from .views import upload_note, my_notes 
from django.contrib.auth.views import LogoutView

urlpatterns = [
    path('', views.home, name='home'),
    path('accounts/register/', views.register, name='register'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('upload/', upload_note, name='upload_note'),
    path('my-notes/', my_notes, name='my_notes'),
    path("take-quiz/", views.take_quiz, name="take_quiz"),
    path("start-quiz/<int:note_id>/", views.start_quiz, name="start_quiz"),
    path("quiz/<int:attempt_id>/", views.quiz_page, name="quiz_page"),
    path("submit-quiz/<int:attempt_id>/", views.submit_quiz, name="submit_quiz"),
    path("logout/", LogoutView.as_view(next_page="login"), name="logout"),
    
    
]