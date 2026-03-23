from django.shortcuts import render ,redirect
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from .forms import CustomUserRegistrationForm
from .forms import NoteUploadForm
from .models import UploadedNote
import PyPDF2
from .ai_engine import generate_summary
from .models import QuizAttempt, QuizQuestion
from .ai_engine import generate_question , generate_answer ,generate_summary ,generate_distractors
import random
from django.contrib.auth import logout

# def custom_logout(request):
#     logout(request)
#     return redirect("login")

def home(request):
    return render(request, 'home.html')

@login_required
def dashboard(request):
    return render(request, 'dashboard.html')

# def register(request):
#     if request.method == "POST":
#         form = CustomUserRegistrationForm(request.POST)
#         if form.is_valid():
#             user = form.save()
#             login(request, user)
#             return redirect('dashboard')
#     else:
#         form = CustomUserRegistrationForm()
#     return render(request, 'register.html', {'form': form})
def register(request):
    if request.method == "POST":
        form = CustomUserRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            print("USER SAVED:", user.username)
            login(request, user)
            return redirect('dashboard')
        else:
            print("FORM ERRORS:", form.errors)   #ailearningapp2026   123
    else:
        form = CustomUserRegistrationForm()

    return render(request, 'register.html', {'form': form})

#notes upload

@login_required
def upload_note(request):
    if request.method == "POST":
        form = NoteUploadForm(request.POST, request.FILES)
        if form.is_valid():
            note = form.save(commit=False)
            note.user = request.user

            pdf = request.FILES['pdf_file']
            reader = PyPDF2.PdfReader(pdf)
            text = ""

            for page in reader.pages:
                text += page.extract_text() or ""

            note.extracted_text = text
            mode = form.cleaned_data['summary_type']
            note.summary = generate_summary(text, mode)
            note.summary_type = mode
            note.save()

            return redirect('my_notes')
    else:
        form = NoteUploadForm()

    return render(request, "upload_note.html", {"form": form})

@login_required
def my_notes(request):
    notes = UploadedNote.objects.filter(user=request.user).order_by('-uploaded_at')
    return render(request, "my_notes.html", {"notes": notes})


@login_required
def take_quiz(request):
    notes = UploadedNote.objects.filter(user=request.user)
    return render(request, "take_quiz.html", {"notes": notes})


@login_required
def start_quiz(request, note_id):

    note = UploadedNote.objects.get(id=note_id, user=request.user)

    attempt = QuizAttempt.objects.create(
        user=request.user,
        note=note,
        total_questions=5
    )

    # Take first 5 meaningful chunks from summary
    text = note.extracted_text

    chunks = []
    words = text.split()

    for i in range(0, len(words), 120):
        chunk = " ".join(words[i:i+120])
        chunks.append(chunk)

    chunks = chunks[:5]

    for chunk in chunks:

        chunk = chunk.strip()

        if not chunk:
            continue

        question = generate_question(chunk)

        if not question or len(question) < 10:
            continue

        correct_answer = generate_answer(question, chunk)

        if not correct_answer or len(correct_answer) < 3:
            continue

        distractors = generate_distractors(correct_answer, note.summary)

        # distractors = [
        #     correct_answer + " (variation)",
        #     "Incorrect interpretation",
        #     "Unrelated concept"
        # ]

        options = [correct_answer] + distractors
        random.shuffle(options)

        correct_letter = ["A", "B", "C", "D"][options.index(correct_answer)]

        QuizQuestion.objects.create(
            attempt=attempt,
            question=question.strip(),
            option_a=options[0],
            option_b=options[1],
            option_c=options[2],
            option_d=options[3],
            correct_option=correct_letter
        )

    return redirect("quiz_page", attempt_id=attempt.id)
@login_required
def submit_quiz(request, attempt_id):

    attempt = QuizAttempt.objects.get(id=attempt_id, user=request.user)
    questions = QuizQuestion.objects.filter(attempt=attempt)

    score = 0

    for q in questions:
        selected = request.POST.get(f"q{q.id}")

        if selected:
            q.selected_option = selected
            q.save()

            if q.selected_option == q.correct_option:
                score += 1

    attempt.score = score
    attempt.save()

    return render(request, "quiz_result.html", {
        "attempt": attempt,
        "questions": questions
    })


@login_required
def quiz_page(request, attempt_id):

    attempt = QuizAttempt.objects.get(id=attempt_id, user=request.user)
    questions = QuizQuestion.objects.filter(attempt=attempt)

    return render(request, "quiz.html", {
        "attempt": attempt,
        "questions": questions
    })

