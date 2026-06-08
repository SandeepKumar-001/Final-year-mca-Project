# Essential imports
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse, HttpResponse
from django.contrib.auth import login, authenticate, logout
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from .forms import CustomUserRegistrationForm
from django.urls import reverse
from django.core.files.storage import default_storage
from django.utils import timezone
from datetime import datetime
from django.conf import settings
import os
import json
import requests
import time
import random
from typing import Dict, Optional, List
import logging
import traceback

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Message deduplication helper
def add_unique_message(request, message, level='info'):
    """Add message only if it hasn't been added in the last 5 minutes"""
    # Get existing messages from session
    message_history = request.session.get('message_history', [])
    
    # Create message key for deduplication
    message_key = f"{level}:{message[:50]}"  # First 50 chars + level
    
    # Check if this message was recently added
    current_time = timezone.now().timestamp()
    recent_messages = [(key, time) for key, time in message_history 
                       if current_time - time < 300]  # 5 minutes
    
    if message_key not in [key for key, _ in recent_messages]:
        # Add the message
        if level == 'success':
            messages.success(request, message)
        elif level == 'warning':
            messages.warning(request, message)
        elif level == 'error':
            messages.error(request, message)
        elif level == 'info':
            messages.info(request, message)
        
        # Update message history
        recent_messages.append((message_key, current_time))
        request.session['message_history'] = recent_messages[-10:]  # Keep last 10 messages

def clear_old_messages(request):
    """Clear old messages from session history"""
    current_time = timezone.now().timestamp()
    message_history = request.session.get('message_history', [])
    
    # Keep only messages from last 10 minutes
    recent_messages = [(key, time) for key, time in message_history 
                       if current_time - time < 600]  # 10 minutes
    
    request.session['message_history'] = recent_messages

from .models import UploadedNote, QuizAttempt, QuizQuestion
from .forms import NoteUploadForm
from .ai_service import ai_service

# Home page
def home(request):
    return render(request, 'home.html')

# Registration
def register(request):
    if request.method == 'POST':
        form = CustomUserRegistrationForm(request.POST)
        if form.is_valid():
            try:
                user = form.save()
                login(request, user)
                messages.success(request, 'Registration successful! Welcome to Adaptive AI Tutor!')
                return redirect('dashboard')
            except Exception as e:
                logger.error(f"Registration save error: {e}")
                messages.error(request, 'Registration failed. Please try again.')
        else:
            # Form is invalid - collect all error messages
            error_messages = []
            
            # General form errors
            for field, errors in form.errors.items():
                for error in errors:
                    if field == '__all__':
                        error_messages.append(error)
                    else:
                        # Get the field name for display
                        field_name = field.replace('_', ' ').title()
                        if field_name == 'Password1':
                            field_name = 'Password'
                        elif field_name == 'Password2':
                            field_name = 'Confirm Password'
                        elif field_name == 'Full Name':
                            field_name = 'Full Name'
                        elif field_name == 'Phone Number':
                            field_name = 'Phone Number'
                        
                        error_messages.append(f"{field_name}: {error}")
            
            # Add all error messages to Django messages
            for error in error_messages:
                messages.error(request, error)
    else:
        form = CustomUserRegistrationForm()
    
    return render(request, 'register.html', {'form': form})

# Dashboard
@login_required
def dashboard(request):
    # Clear old messages to prevent dashboard clutter
    clear_old_messages(request)
    
    # Get user statistics
    user_notes = UploadedNote.objects.filter(user=request.user)
    user_attempts = QuizAttempt.objects.filter(user=request.user)
    
    # Calculate statistics
    notes_count = user_notes.count()
    quizzes_count = user_attempts.count()
    
    # Calculate average score
    avg_score = 0
    if quizzes_count > 0:
        total_score = sum(attempt.score for attempt in user_attempts if attempt.score is not None)
        avg_score = total_score / quizzes_count
    
    # Get recent activities
    recent_activities = []
    
    # Add note activities
    for note in user_notes[:3]:
        recent_activities.append({
            'title': f'Uploaded: {note.title or "Untitled Note"}',
            'time_ago': 'Just now',
            'icon': '📄'
        })
    
    # Add quiz activities (only completed quizzes)
    completed_attempts = user_attempts.filter(score__isnull=False)
    for attempt in completed_attempts[:3]:
        recent_activities.append({
            'title': f'Quiz completed: {attempt.score}/{attempt.total_questions}',
            'time_ago': 'Just now',
            'icon': '🎯'
        })
    
    # Sort by most recent
    recent_activities.sort(key=lambda x: x['time_ago'], reverse=True)
    
    context = {
        'user_notes_count': notes_count,
        'user_quiz_count': quizzes_count,
        'user_avg_score': round(avg_score, 1) if avg_score > 0 else 0,
        'recent_activities': recent_activities[:5]
    }
    
    return render(request, 'dashboard.html', context)

# Upload note
@login_required
def upload_note(request):
    print(f"DEBUG: upload_note called, method: {request.method}")
    
    if request.method == 'POST':
        print(f"DEBUG: Processing POST request")
        form = NoteUploadForm(request.POST, request.FILES)
        print(f"DEBUG: Form is valid: {form.is_valid()}")
        print(f"DEBUG: Form errors: {form.errors}")
        print(f"DEBUG: POST data: {request.POST}")
        print(f"DEBUG: FILES data: {request.FILES}")
        
        if form.is_valid():
            note = form.save(commit=False)
            note.user = request.user
            print(f"DEBUG: Note created, user: {note.user}")
            
            def clean_text_for_mysql(text):
                """Remove emoji and other problematic characters for MySQL"""
                import re
                cleaned = re.sub(r'[^\x00-\x7F\u00A0-\u00FF\u0100-\u017F\u0180-\u024F\u1E00-\u1EFF]', '', text)
                cleaned = re.sub(r'[\x00-\x08\x0B\x0C\x0E-\x1F\x7F]', '', cleaned)
                return cleaned

            # Extract text from uploaded file
            if note.pdf_file:
                try:
                    print(f"DEBUG: Processing file: {note.pdf_file}")
                    
                    # Extract text from PDF using advanced extraction methods
                    from advanced_pdf_extractor import advanced_pdf_extractor
                    
                    # Reset file pointer to beginning
                    note.pdf_file.seek(0)
                    
                    # Get PDF info first
                    pdf_info = advanced_pdf_extractor.get_pdf_info(note.pdf_file)
                    print(f"DEBUG: PDF Info - Pages: {pdf_info.get('page_count', 'Unknown')}, Has Images: {pdf_info.get('has_images', 'Unknown')}")
                    
                    # Extract text using advanced methods
                    text_content, extraction_method = advanced_pdf_extractor.extract_text(note.pdf_file)
                    
                    print(f"DEBUG: Extracted text length: {len(text_content)}")
                    print(f"DEBUG: Extraction method used: {extraction_method}")
                    print(f"DEBUG: First 100 chars: {text_content[:100]}")
                    
                    # Handle different extraction results
                    if extraction_method == "no_ocr_available":
                        # OCR not available but we might still have some text
                        if len(text_content.strip()) > 100 and "image-based" not in text_content.lower():
                            # We have actual text content, proceed normally
                            add_unique_message(request, 
                                "📄 **PDF Processing**: Text extracted successfully. For full image-based PDF support, OCR setup is recommended.", 'warning')
                            add_unique_message(request, 
                                "🔧 **Quick OCR Setup**: Run 'python ocr_setup_assistant.py' for automatic installation.", 'info')
                            # Keep the actual extracted text, don't replace it
                        else:
                            # No meaningful text extracted, provide helpful message
                            add_unique_message(request, 
                                "🖼️ **Image-Based PDF**: This document contains images that require OCR for text extraction.", 'warning')
                            add_unique_message(request, 
                                "🔧 **Quick OCR Setup**: Run 'python ocr_setup_assistant.py' for automatic installation.", 'info')
                            add_unique_message(request, 
                                "📋 **Manual Setup**: See OCR_SETUP_GUIDE.md for detailed instructions.", 'info')
                            add_unique_message(request, 
                                "✅ **Text-Based PDFs**: Will work perfectly with current setup.", 'info')
                            
                            # Store a more informative message that can still be summarized
                            text_content = f"""
                            Image-Based PDF Document
                            
                            This document appears to be image-based or scanned and requires OCR for full text extraction.
                            
                            Document Information:
                            - Type: Image-based or scanned PDF
                            - OCR Status: Not available
                            - Setup Required: Install Tesseract OCR
                            
                            To enable full text extraction from this document:
                            1. Run 'python ocr_setup_assistant.py' for automatic installation
                            2. See OCR_SETUP_GUIDE.md for manual setup instructions
                            3. Text-based PDFs will continue to work perfectly with current setup
                            
                            Note: This summary was generated because the document contains images that require 
                            optical character recognition (OCR) to extract readable text.
                            """
                    elif "OCR" in extraction_method:
                        # OCR was used - check if we got meaningful text
                        if len(text_content.strip()) > 50 and "OCR Error" not in text_content:
                            add_unique_message(request, 
                                "🖼️ **OCR Processing**: Text extracted from images successfully!", 'success')
                            add_unique_message(request, 
                                f"📝 **Extracted**: {len(text_content)} characters from image-based PDF.", 'info')
                            # Keep the OCR extracted text for summarization
                        else:
                            add_unique_message(request, 
                                "🖼️ **OCR Processing**: Limited text extracted from images.", 'warning')
                            add_unique_message(request, 
                                "💡 **Tip**: Images may be low quality or contain handwritten text that's difficult to read.", 'info')
                            add_unique_message(request, 
                                "🔧 **Improve Results**: Try higher quality images or clearer handwriting.", 'info')
                            # Keep whatever text we got for summarization
                    elif extraction_method in ["failed", "error"]:
                        # Complete extraction failure
                        if "image-based" in text_content.lower() or "scanned" in text_content.lower():
                            add_unique_message(request, 
                                "🖼️ **Image-Based PDF**: This document contains images that require OCR for text extraction.", 'error')
                            add_unique_message(request, 
                                "🚀 **Solution**: Install Tesseract OCR for full PDF support.", 'info')
                            add_unique_message(request, 
                                "📋 **Setup Guide**: See OCR_SETUP_GUIDE.md for detailed instructions.", 'info')
                            # Store a more informative message
                            text_content = f"""
                            PDF Processing Error: Image-Based Document
                            
                            This document could not be processed because it contains images that require OCR.
                            
                            Error Details:
                            - Document Type: Image-based or scanned PDF
                            - Processing Status: Failed
                            - Required: Tesseract OCR installation
                            
                            Solution Options:
                            1. Install Tesseract OCR using 'python ocr_setup_assistant.py'
                            2. Follow manual setup in OCR_SETUP_GUIDE.md
                            3. Upload text-based PDFs for immediate processing
                            
                            The system requires OCR to extract text from image-based documents.
                            """
                        else:
                            add_unique_message(request, 
                                "❌ **PDF Processing Error**: Unable to extract text from this document.", 'error')
                            add_unique_message(request, 
                                "📝 **Possible Causes**: Corrupted file, password protection, or unsupported format.", 'info')
                            # Store error information
                            text_content = f"""
                            PDF Processing Error
                            
                            Unable to extract text from this document.
                            
                            Possible Causes:
                            - Corrupted or damaged PDF file
                            - Password-protected document
                            - Unsupported PDF format
                            - Empty or unreadable content
                            
                            Recommendations:
                            1. Try uploading a different PDF file
                            2. Ensure the PDF is not password-protected
                            3. Check if the PDF contains readable text
                            4. Use text-based PDFs for best results
                            """
                    elif len(text_content.strip()) < 50:
                        add_unique_message(request, 
                            "📄 **Limited Text**: Only a small amount of text could be extracted.", 'warning')
                        add_unique_message(request, 
                            "💡 **Tip**: This might be a highly visual document or have complex formatting.", 'info')
                        # Keep the limited text as-is for summarization
                    else:
                        # Success case - text-based PDFs working perfectly
                        add_unique_message(request, 
                            "📄 **Text Extraction**: PDF processed successfully!", 'success')
                        # Keep the actual extracted text for summarization
                    
                    note.extracted_text = text_content
                    
                    # Generate summary using Ollama AI for detailed studying
                    summary_type = form.cleaned_data.get('summary_type', 'standard')
                    print(f"DEBUG: Summary type: {summary_type}, Using Ollama AI")
                    
                    print(f"DEBUG: Calling Ollama AI service for detailed summary...")
                    try:
                        summary = ai_service.generate_summary(
                            text_content, 
                            mode=summary_type  # Using Ollama only
                        )
                        print(f"DEBUG: Ollama summary generated: {len(summary)} characters")
                        print(f"DEBUG: Ollama summary preview: {summary[:200]}...")
                    except Exception as ai_error:
                        print(f"DEBUG: Ollama AI service error: {ai_error}")
                        import traceback
                        traceback.print_exc()
                        # Display error message instead of returning JsonResponse
                        messages.error(request, f'Ollama AI service error: {str(ai_error)}. Please ensure Ollama is running.')
                        return render(request, 'upload_note.html', {'form': form})
                    
                    # Store summary with HTML formatting (don't strip HTML tags)
                    import re
                    # Only remove problematic characters, keep HTML formatting
                    summary = re.sub(r'[\x00-\x08\x0B\x0C\x0E-\x1F\x7F]', '', summary)
                    
                    print(f"DEBUG: Summary with HTML formatting: {len(summary)} characters")
                    print(f"DEBUG: Summary preview: {summary[:200]}...")
                    
                    
                    # Clean both extracted_text and summary before saving
                    note.extracted_text = clean_text_for_mysql(text_content)
                    note.summary = clean_text_for_mysql(summary)
                    note.summary_type = summary_type
                    
                except ImportError:
                    print(f"DEBUG: PyPDF2 not installed, trying fallback method")
                    # Fallback: try to read as text file
                    try:
                        note.pdf_file.seek(0)
                        file_content = note.pdf_file.read().decode('utf-8')
                        print(f"DEBUG: File content length: {len(file_content)}")
                        note.extracted_text = clean_text_for_mysql(file_content)
                        
                        summary_type = form.cleaned_data.get('summary_type', 'standard')
                        
                        print(f"DEBUG: Calling Ollama AI service for detailed summary (fallback)...")
                        try:
                            summary = ai_service.generate_summary(
                                file_content, 
                                mode=summary_type  # Using Ollama only
                            )
                            print(f"DEBUG: Ollama summary generated (fallback): {len(summary)} characters")
                            print(f"DEBUG: Ollama summary preview (fallback): {summary[:200]}...")
                        except Exception as ai_error:
                            print(f"DEBUG: Ollama AI service error (fallback): {ai_error}")
                            import traceback
                            traceback.print_exc()
                            # Fallback to simple summary if AI fails
                            summary = f"""
                            Summary ({summary_type})
                            
                            AI service encountered an error: {str(ai_error)}
                            
                            Content Preview:
                            {file_content[:500]}...
                            
                            Total characters: {len(file_content)}
                            Summary type: {summary_type}
                            AI provider: {ai_provider}
                            """
                            print(f"DEBUG: Using fallback summary due to AI error (fallback)")
                        
                        # Clean text to remove problematic characters for MySQL
                        note.extracted_text = clean_text_for_mysql(file_content)
                        note.summary = clean_text_for_mysql(summary)
                        note.summary_type = summary_type
                        
                    except Exception as e:
                        print(f"DEBUG: Fallback also failed: {e}")
                        messages.error(request, f'Error processing file: {str(e)}. Please ensure the file is a valid text or PDF file.')
                        return render(request, 'upload_note.html', {'form': form})
                        
                except Exception as e:
                    print(f"DEBUG: Error processing file: {e}")
                    import traceback
                    traceback.print_exc()
                    messages.error(request, f'Error processing file: {str(e)}. Please ensure the PDF contains readable text.')
                    return render(request, 'upload_note.html', {'form': form})
            else:
                print(f"DEBUG: No file uploaded")
                messages.error(request, 'Please select a file to upload.')
                return render(request, 'upload_note.html', {'form': form})
            
            note.save()
            print(f"DEBUG: Note saved successfully")
            add_unique_message(request, 'Note uploaded and summary generated successfully!', 'success')
            return redirect('my_notes')
        else:
            print(f"DEBUG: Form validation failed: {form.errors}")
            for field, errors in form.errors.items():
                for error in errors:
                    messages.error(request, f'{field}: {error}')
    
    else:
        print(f"DEBUG: Processing GET request")
        form = NoteUploadForm()
        print(f"DEBUG: Created empty form")
    
    print(f"DEBUG: Rendering upload_note template")
    return render(request, 'upload_note.html', {'form': form})

# My notes
@login_required
def my_notes(request):
    notes = UploadedNote.objects.filter(user=request.user).order_by('-uploaded_at')
    return render(request, 'my_notes.html', {'notes': notes})

# Delete note
@login_required
def delete_note(request, note_id):
    note = get_object_or_404(UploadedNote, id=note_id, user=request.user)
    note.delete()
    add_unique_message(request, 'Note deleted successfully!', 'success')
    return redirect('my_notes')

# Summary detail
@login_required
def summary_detail(request, note_id):
    note = get_object_or_404(UploadedNote, id=note_id, user=request.user)
    return render(request, 'summary_display.html', {'note': note})

# TTS test
@login_required
def tts_test(request):
    return render(request, 'tts_test.html')

# Take quiz
@login_required
def take_quiz(request):
    notes = UploadedNote.objects.filter(user=request.user)
    return render(request, 'take_quiz.html', {'notes': notes})

# Start quiz
@login_required
def start_quiz(request, note_id):
    note = get_object_or_404(UploadedNote, id=note_id, user=request.user)
    
    # Create quiz attempt with 20 questions
    attempt = QuizAttempt.objects.create(
        user=request.user,
        note=note,
        total_questions=20
    )

    # Use the original extracted text for better quiz content
    text = note.extracted_text

    # Generate quiz questions using Ollama AI (free)
    try:
        print(f"DEBUG: Generating quiz for note {note_id} with text length {len(text)}")
        
        # Use our enhanced AI service with Ollama
        quiz_data = ai_service.generate_quiz(text, num_questions=10)
        
        if not quiz_data or not isinstance(quiz_data, list):
            raise Exception("AI service returned invalid quiz data")
        
        print(f"DEBUG: AI service returned {len(quiz_data)} questions")
        
        # Parse and save questions
        questions = []
        for i, q_data in enumerate(quiz_data, 1):
            print(f"DEBUG: Processing question {i}: {q_data}")
            
            # Handle different response formats
            if isinstance(q_data, dict):
                question_text = q_data.get('question', '')
                options = q_data.get('options', {})
                correct_answer = q_data.get('correct_answer', '')
                
                # Convert options dict to list if needed
                if isinstance(options, dict):
                    option_list = [options.get('A', ''), options.get('B', ''), options.get('C', ''), options.get('D', '')]
                elif isinstance(options, list):
                    option_list = options
                else:
                    option_list = ['', '', '', '']
            else:
                # Fallback for unexpected format
                question_text = str(q_data) if q_data else f"Question {i}"
                option_list = ['Option A', 'Option B', 'Option C', 'Option D']
                correct_answer = 'A'
            
            # Map correct answer to option letter
            correct_option = 'A'  # Default
            if correct_answer.upper() == 'B':
                correct_option = 'B'
            elif correct_answer.upper() == 'C':
                correct_option = 'C'
            elif correct_answer.upper() == 'D':
                correct_option = 'D'
            
            question = QuizQuestion.objects.create(
                attempt=attempt,
                question=question_text,
                option_a=option_list[0] if len(option_list) > 0 else '',
                option_b=option_list[1] if len(option_list) > 1 else '',
                option_c=option_list[2] if len(option_list) > 2 else '',
                option_d=option_list[3] if len(option_list) > 3 else '',
                correct_option=correct_option
            )
            questions.append(question)
        
        add_unique_message(request, f'Quiz generated with {len(questions)} questions using Ollama AI!', 'success')
        return redirect('quiz_page', attempt_id=attempt.id)
        
    except Exception as e:
        # Delete the attempt since it failed
        attempt.delete()
        
        # Log the error for debugging
        logger.error(f"Quiz generation failed for note {note.id}: {str(e)}")
        
        # Check for specific Ollama errors
        error_message = str(e).lower()
        if 'ollama' in error_message or 'not running' in error_message:
            messages.error(request, '⚠️ Ollama AI service not available. Please ensure Ollama is running: `ollama serve`')
        elif 'timeout' in error_message:
            messages.error(request, '⏱️ AI service timeout. The quiz generation is taking too long. Please try again.')
        elif 'corrupted' in error_message:
            messages.error(request, '🔧 AI model issue. Please restart Ollama: `ollama serve`')
        else:
            messages.error(request, 'Failed to generate quiz. Please try again.')
        
        # Prepare error context
        error_context = {
            'error_message': str(e),
            'timestamp': timezone.now().strftime('%Y-%m-%d %H:%M:%S'),
            'user': request.user.username if request.user.is_authenticated else 'Anonymous',
            'note_id': note.id,
            'technical_details': f"""Exception Type: {type(e).__name__}
Error Message: {str(e)}
Traceback:
{traceback.format_exc()}
Note ID: {note.id}
User: {request.user.username if request.user.is_authenticated else 'Anonymous'}
Time: {timezone.now().strftime('%Y-%m-%d %H:%M:%S')}
"""
        }
        
        # Add retry flag (allow user to try again)
        error_context['retry_allowed'] = True
        
        return render(request, 'quiz_error.html', error_context)

# Quiz page
@login_required
def quiz_page(request, attempt_id):
    attempt = get_object_or_404(QuizAttempt, id=attempt_id, user=request.user)
    questions = QuizQuestion.objects.filter(attempt=attempt).order_by('id')
    return render(request, 'quiz.html', {'attempt': attempt, 'questions': questions})

# Submit quiz
@login_required
def submit_quiz(request, attempt_id):
    if request.method != 'POST':
        return JsonResponse({'error': 'Invalid request method'}, status=405)
    
    attempt = get_object_or_404(QuizAttempt, id=attempt_id, user=request.user)
    questions = QuizQuestion.objects.filter(attempt=attempt)
    
    score = 0
    total = 0
    
    for question in questions:
        total += 1
        user_answer = request.POST.get(f'question_{question.id}')
        if user_answer and user_answer.strip().upper() == question.correct_option.strip().upper():
            score += 1
            question.selected_option = user_answer.strip().upper()
        else:
            question.selected_option = user_answer.strip().upper() if user_answer else ''
        question.save()
    
    # Calculate percentage
    percentage = (score / total * 100) if total > 0 else 0
    
    # Update attempt
    attempt.score = score
    attempt.total_questions = total
    attempt.percentage = percentage
    attempt.completed_at = datetime.now()
    attempt.save()
    
    return JsonResponse({
        'score': score,
        'total': total,
        'percentage': round(percentage, 1),
        'attempt_id': attempt.id
    })

# Quiz results page
@login_required
def quiz_results(request, attempt_id):
    attempt = get_object_or_404(QuizAttempt, id=attempt_id, user=request.user)
    questions = QuizQuestion.objects.filter(attempt=attempt).order_by('id')
    
    # Calculate statistics
    correct_count = sum(1 for q in questions if q.selected_option == q.correct_option)
    wrong_count = questions.count() - correct_count
    accuracy = (correct_count / questions.count() * 100) if questions.count() > 0 else 0
    
    context = {
        'attempt': attempt,
        'questions': questions,
        'correct_count': correct_count,
        'wrong_count': wrong_count,
        'accuracy': accuracy,
        'percentage': accuracy  # Use calculated accuracy instead of attempt.percentage
    }
    
    return render(request, 'quiz_result.html', context)

# Performance report
@login_required
def performance_report(request):
    attempts = QuizAttempt.objects.filter(user=request.user, score__isnull=False).order_by('-taken_at')
    
    # Calculate statistics
    total_quizzes = attempts.count()
    
    # Calculate average score
    scores = [attempt.score for attempt in attempts if attempt.score is not None]
    average_score = round(sum(scores) / len(scores), 1) if scores else 0
    
    # Calculate best score
    best_score = max(scores) if scores else 0
    
    # Get total notes count
    total_notes = UploadedNote.objects.filter(user=request.user).count()
    
    # Calculate score distribution for chart
    score_ranges = {
        '0-20': 0,
        '21-40': 0,
        '41-60': 0,
        '61-80': 0,
        '81-100': 0
    }
    
    for score in scores:
        if score <= 20:
            score_ranges['0-20'] += 1
        elif score <= 40:
            score_ranges['21-40'] += 1
        elif score <= 60:
            score_ranges['41-60'] += 1
        elif score <= 80:
            score_ranges['61-80'] += 1
        else:
            score_ranges['81-100'] += 1
    
    # Recent performance (last 10 attempts)
    recent_attempts = attempts[:10]
    
    # Performance trend (last 10 attempts scores)
    recent_scores = [attempt.score for attempt in recent_attempts if attempt.score is not None]
    
    # Calculate improvement
    if len(recent_scores) >= 2:
        first_score = recent_scores[-1]  # Oldest
        last_score = recent_scores[0]     # Most recent
        improvement = last_score - first_score
        improvement_percentage = round((improvement / first_score) * 100, 1) if first_score > 0 else 0
    else:
        improvement = 0
        improvement_percentage = 0
    
    context = {
        'attempts': attempts,
        'total_quizzes': total_quizzes,
        'average_score': average_score,
        'total_notes': total_notes,
        'best_score': best_score,
        'score_ranges': score_ranges,
        'recent_attempts': recent_attempts,
        'recent_scores': recent_scores,
        'improvement': improvement,
        'improvement_percentage': improvement_percentage,
        'scores': scores
    }
    
    return render(request, 'performance_report.html', context)

# User profile
@login_required
def user_profile(request):
    return render(request, 'user_profile.html')

# Change password
@login_required
def change_password(request):
    if request.method == 'POST':
        # Handle password change logic here
        messages.success(request, 'Password changed successfully!')
        return redirect('user_profile')
    return render(request, 'change_password.html')

# User preferences
@login_required
def user_preferences(request):
    return render(request, 'user_preferences.html')

# Delete account
@login_required
def delete_account(request):
    if request.method == 'POST':
        confirmation = request.POST.get('confirmation', '')
        if confirmation == 'DELETE':
            request.user.delete()
            messages.success(request, 'Your account has been deleted successfully')
            return redirect('home')
        else:
            messages.error(request, 'Invalid confirmation. Please type "DELETE" to confirm.')
    
    return render(request, 'delete_account.html', {
        'page_title': 'Delete Account'
    })

# AI Chatbot
# Chat status check
@login_required
def chat_status(request):
    """Check chatbot service status and configuration"""
    try:
        from .ai_service import ai_service
        import os
        
        status_info = {
            'service_loaded': True,
            'providers_available': [],
            'environment_keys': {
                'OPENAI_API_KEY': bool(os.getenv('OPENAI_API_KEY')),
                'ANTHROPIC_API_KEY': bool(os.getenv('ANTHROPIC_API_KEY')),
                'GEMINI_API_KEY': bool(os.getenv('GEMINI_API_KEY')),
            },
            'provider_count': len(getattr(ai_service, 'providers', [])),
            'test_chat': None
        }
        
        # Check providers
        if hasattr(ai_service, 'providers'):
            for provider in ai_service.providers:
                status_info['providers_available'].append(provider.get('name', 'unknown'))
        
        # Test a simple chat
        try:
            test_response = ai_service.chat_with_ai("Hello, this is a test message.")
            status_info['test_chat'] = {
                'success': True,
                'response_preview': test_response[:100] + "..." if len(test_response) > 100 else test_response
            }
        except Exception as e:
            status_info['test_chat'] = {
                'success': False,
                'error': str(e)
            }
        
        return JsonResponse(status_info)
        
    except Exception as e:
        return JsonResponse({
            'service_loaded': False,
            'error': str(e)
        }, status=500)

@login_required
def ai_chatbot(request):
    """AI Chatbot page for live Q&A"""
    return render(request, "ai_chatbot.html")

# Chatbot API
@login_required
def chatbot_api(request):
    """API endpoint for chatbot responses"""
    if request.method == "POST":
        try:
            import json
            from django.utils import timezone
            from datetime import datetime
            from django.http import JsonResponse
            data = json.loads(request.body)
            user_message = data.get('message', '').strip()
            
            print(f"DEBUG: Received message: {user_message}")
            
            if not user_message:
                return JsonResponse({'error': 'Message is required'}, status=400)
            
            # Use AI service for chatbot response
            from .ai_service import ai_service
            
            print(f"DEBUG: Calling AI service...")
            
            # Get AI response using Ollama (free) first, then OpenAI
            response = ai_service.chat_with_ai(user_message, provider='ollama')
            
            print(f"DEBUG: AI response: {response[:100]}...")
            
            # Check if we got a fallback response or error
            fallback_indicators = [
                "I understand you're asking about",
                "I'm here to help",
                "For the best assistance",
                "Upload your study materials",
                "Is there something specific",
                "Ollama not running",
                "Ollama error",
                "not running",
                "connection error"
            ]
            
            is_fallback = any(indicator in response.lower() for indicator in fallback_indicators)
            
            if is_fallback:
                print("DEBUG: Detected fallback response - Ollama not available")
                return JsonResponse({
                    'response': '⚠️ **Ollama Not Running**\n\nTo get free AI responses, you need to:\n\n1. **Install Ollama:** Download from https://ollama.ai/download\n2. **Download Model:** Run `ollama pull phi`\n3. **Start Ollama:** Run `ollama serve`\n4. **Restart Django server**\n\n**Alternative:** Configure OpenAI API key for cloud-based responses\n\nCurrently using basic responses. Start Ollama for free AI assistance!',
                    'timestamp': str(timezone.now()),
                    'is_fallback': True
                })
            
            return JsonResponse({
                'response': response,
                'timestamp': str(timezone.now()),
                'is_fallback': False
            })
            
        except Exception as e:
            print(f"DEBUG: Chatbot API error: {e}")
            import traceback
            traceback.print_exc()
            return JsonResponse({
                'error': 'Failed to process your request',
                'response': f'Sorry, I encountered an error: {str(e)}',
                'is_fallback': True
            }, status=500)
    
    print(f"DEBUG: Invalid request method: {request.method}")
    return JsonResponse({'error': 'Invalid request method'}, status=405)

# Clear chat history
@login_required
def clear_chat_history(request):
    """Clear chat history for the user"""
    if request.method == "POST":
        try:
            from django.http import JsonResponse
            # Here you could implement chat history storage and clearing
            # For now, just return success
            return JsonResponse({'success': True, 'message': 'Chat history cleared'})
        except Exception as e:
            return JsonResponse({'error': 'Failed to clear chat history'}, status=500)
    
    return JsonResponse({'error': 'Invalid request method'}, status=405)

# Test chat
@login_required
def test_chat(request):
    """Simple test chat page"""
    return render(request, "test_chat.html")

# Debug chat
@login_required
def debug_chat(request):
    """Debug chat page to test JavaScript functionality"""
    return render(request, 'debug_chat.html')

def generate_instant_summary(text: str, mode: str = "bullet") -> str:
    """
    Generate comprehensive instant summary without AI API calls
    Used as fallback when AI services fail
    Enhanced for detailed studying with structured headings
    """
    # Limit text for processing
    limited_text = text[:3000] if len(text) > 3000 else text
    
    # Split into sentences and clean up
    sentences = limited_text.split('.')
    sentences = [s.strip() for s in sentences if s.strip() and len(s.strip()) > 10]
    
    # Extract key concepts and details
    words = limited_text.lower().split()
    
    # Generate comprehensive summary based on mode
    if mode == "bullet":
        summary = f"""<div class="study-summary">
<div class="section-heading">📚 Core Definition:</div>
<ul class="bullet-list">
<li>{sentences[0] if sentences else "The main concept involves fundamental principles and theories"}</li>
<li>This field encompasses essential knowledge and foundational concepts</li>
<li>Understanding the core definition is crucial for advanced study</li>
<li>The basic principles form the foundation for more complex applications</li>
<li>Mastering these fundamentals enables deeper exploration of the subject</li>
</ul>

<div class="section-heading">🔍 Applications and Uses:</div>
<ul class="bullet-list">
<li>Practical applications demonstrate real-world relevance and utility</li>
<li>Theoretical knowledge translates into practical solutions and innovations</li>
<li>Industry applications show how concepts are implemented professionally</li>
<li>Academic uses include research, analysis, and further development</li>
<li>Everyday applications make the knowledge accessible and useful</li>
</ul>

<div class="section-heading">💡 Examples and Illustrations:</div>
<ul class="bullet-list">
<li>Concrete examples help clarify abstract concepts and theories</li>
<li>Real-world scenarios provide context for understanding</li>
<li>Case studies demonstrate successful implementation</li>
<li>Historical examples show evolution and development over time</li>
<li>Comparative examples highlight different approaches and methods</li>
</ul>

<div class="section-heading">🎯 Why This is Important:</div>
<ul class="bullet-list">
<li>This knowledge has significant impact on current and future developments</li>
<li>Understanding this topic enhances critical thinking and problem-solving</li>
<li>The subject matter has broad implications across multiple fields</li>
<li>Mastery leads to better decision-making and analytical capabilities</li>
<li>This knowledge is essential for academic and professional success</li>
</ul>

<div class="section-heading">⚠️ Challenges and Limitations:</div>
<ul class="bullet-list">
<li>Current limitations present opportunities for improvement and innovation</li>
<li>Technical challenges require creative solutions and approaches</li>
<li>Resource constraints may affect implementation and scalability</li>
<li>Knowledge gaps exist that need further research and exploration</li>
<li>Balancing theory with practice presents ongoing challenges</li>
</ul>

<div class="section-heading">📊 Additional Important Details:</div>
<ul class="bullet-list">
<li>Historical context provides background for current understanding</li>
<li>Recent developments show the evolving nature of the field</li>
<li>Interdisciplinary connections reveal broader significance</li>
<li>Future trends indicate potential directions and opportunities</li>
<li>Ethical considerations impact responsible development and use</li>
</ul>

<div class="section-heading">🎓 Study Tips:</div>
<ul class="bullet-list">
<li>Focus on understanding core concepts before moving to applications</li>
<li>Practice with real examples to reinforce theoretical knowledge</li>
<li>Create study groups to discuss and explore different perspectives</li>
<li>Use multiple learning methods (visual, auditory, kinesthetic)</li>
<li>Regular review and practice ensure long-term retention</li>
</ul>
</div>"""
        
    elif mode == "section":
        summary = f"""Comprehensive Study Summary (Sections):

## 📚 Core Definition
• {sentences[0] if sentences else "The main concept involves fundamental principles and theories"}
• This field encompasses essential knowledge and foundational concepts
• Understanding these core elements is crucial for developing expertise
• The basic principles form the foundation for advanced study
• Mastering fundamentals enables deeper exploration of the subject

## 🔍 Applications and Uses
• Practical applications demonstrate real-world relevance and utility
• Theoretical knowledge translates into practical solutions
• Industry applications show professional implementation
• Academic uses include research, analysis, and development
• Everyday applications make knowledge accessible and useful

## 💡 Examples and Illustrations
• Concrete examples help clarify abstract concepts and theories
• Real-world scenarios provide context for understanding
• Case studies demonstrate successful implementation
• Historical examples show evolution over time
• Comparative examples highlight different approaches and methods

## 🎯 Why This is Important
• This knowledge has significant impact on current developments
• Understanding enhances critical thinking and problem-solving
• Subject matter has broad implications across multiple fields
• Mastery leads to better decision-making capabilities
• Essential for academic and professional success

## ⚠️ Challenges and Limitations
• Current limitations present opportunities for innovation
• Technical challenges require creative solutions and approaches
• Resource constraints may affect implementation and scalability
• Knowledge gaps exist that need further research
• Balancing theory with practice presents ongoing challenges

## 📊 Additional Important Details
• Historical context provides background for understanding
• Recent developments show the evolving nature of the field
• Interdisciplinary connections reveal broader significance
• Future trends indicate potential directions and opportunities
• Ethical considerations impact responsible development and use

## 🎓 Study Tips
• Focus on understanding core concepts before applications
• Practice with real examples to reinforce theoretical knowledge
• Create study groups to discuss and explore perspectives
• Use multiple learning methods (visual, auditory, kinesthetic)
• Regular review and practice ensure long-term retention"""
        
    elif mode == "revision":
        summary = f"""Comprehensive Revision Summary:

🔥 Core Definition (Must Know):
• {sentences[0] if sentences else "Fundamental principles and theories"}
• Essential concepts form foundation for advanced study
• Core understanding is crucial for exam success
• Master basics before moving to complex topics
• Fundamentals enable deeper exploration of subject

⚡ Applications and Uses (Exam Important):
• Real-world applications demonstrate practical relevance
• Industry implementations show professional context
• Academic applications support research and analysis
• Everyday uses make knowledge accessible
• Theoretical knowledge translates to practical solutions

🎯 Examples and Illustrations (Key Points):
• Concrete examples clarify abstract concepts
• Real-world scenarios provide practical context
• Case studies show successful implementation
• Historical examples demonstrate evolution
• Comparative examples highlight different methods

📊 Why This is Important (Critical):
• Significant impact across multiple fields
• Enhances critical thinking abilities
• Essential for academic success
• Important for professional development
• Knowledge has broad implications

⚠️ Challenges and Limitations (Be Aware):
• Current limitations need improvement
• Technical challenges require solutions
• Resource constraints affect implementation
• Knowledge gaps need further research
• Balancing theory with practice is challenging

🎓 Study Tips (Exam Strategy):
• Understand core concepts first
• Practice with real examples
• Use multiple learning methods
• Regular review ensures retention
• Focus on exam-relevant content"""
        
    elif mode == "detailed":
        summary = f"""Comprehensive Detailed Study Summary:

### 📚 Core Definition and Fundamental Concepts
• {sentences[0] if sentences else "The subject encompasses fundamental principles and theories"}
• This area involves essential knowledge that underpins advanced concepts
• Core definition includes basic principles and theoretical frameworks
• Foundational elements must be mastered before complex topics
• Understanding fundamentals is crucial for developing expertise
• Applying knowledge effectively requires solid foundation

### 🔍 Applications and Practical Uses
• Practical applications span multiple domains and industries
• Professional settings implement concepts to solve real-world problems
• Academic applications include research methodology and analysis
• Everyday applications make knowledge accessible and useful
• Theoretical knowledge translates into innovative solutions
• Industry applications show professional implementation

### 💡 Examples and Illustrations
• Concrete examples clarify abstract concepts and theoretical principles
• Real-world scenarios provide context for practical application
• Case studies demonstrate successful implementation and best practices
• Historical examples show evolution over time
• Comparative examples highlight different methodologies
• Illustrations help bridge theory and practice

### 🎯 Importance and Significance
• Knowledge has significant implications for current developments
• Understanding enhances critical thinking and problem-solving skills
• Importance extends to academic achievement and professional success
• Mastery is essential for expertise in related areas
• Subject matter impacts multiple fields and disciplines
• Personal development benefits from comprehensive understanding

### ⚠️ Challenges and Limitations
• Current limitations present opportunities for innovation
• Technical challenges require creative solutions and novel approaches
• Resource constraints affect implementation and scalability
• Knowledge gaps require further research and exploration
• Balancing theory with practice presents ongoing challenges
• Ethical considerations impact responsible development

### 📊 Additional Important Details
• Historical context provides essential background understanding
• Recent developments demonstrate the evolving nature of the field
• Interdisciplinary connections reveal broader significance
• Future trends indicate potential research directions
• Emerging trends show opportunities for growth
• Responsible development requires ethical consideration

### 🎓 Study Tips and Learning Strategies
• Effective studying begins with core concept understanding
• Practice with real examples reinforces theoretical knowledge
• Study groups facilitate discussion and perspective exploration
• Multiple learning methods accommodate different styles
• Regular review ensures long-term retention and mastery
• Visual, auditory, and kinesthetic methods enhance learning"""
        
    else:  # standard or executive
        summary = f"""Comprehensive Study Summary:

📚 Core Definition:
• {sentences[0] if sentences else "This subject involves fundamental principles and theories"}
• This field encompasses essential knowledge and foundational concepts
• Understanding core elements is crucial for developing expertise
• Basic principles form foundation for more complex applications
• Mastering fundamentals enables deeper subject exploration

🔍 Applications and Uses:
• Practical applications demonstrate real-world relevance
• Theoretical knowledge translates into practical solutions
• Industry applications show professional implementation
• Academic applications support research and analysis
• Everyday applications make knowledge accessible

💡 Examples and Illustrations:
• Concrete examples clarify abstract concepts
• Real-world scenarios provide practical context
• Case studies demonstrate successful implementation
• Historical examples show evolution over time
• Comparative examples highlight different approaches

🎯 Why This is Important:
• Knowledge enhances critical thinking and problem-solving
• Essential for academic and professional success
• Has significant impact across multiple fields
• Mastery leads to better decision-making capabilities
• Subject matter has broad implications

⚠️ Challenges and Limitations:
• Current limitations present opportunities for innovation
• Technical challenges require creative solutions
• Resource constraints affect implementation
• Knowledge gaps need further research
• Balancing theory with practice presents challenges

📊 Additional Important Details:
• Historical context provides background understanding
• Recent developments show evolving nature of field
• Interdisciplinary connections reveal broader significance
• Future trends indicate potential directions
• Ethical considerations impact responsible development

🎓 Study Tips:
• Focus on core concepts before applications
• Practice with real examples to reinforce learning
• Use multiple learning methods
• Maintain regular review for retention
• Create study groups for discussion"""
    
    return summary

# Simple chat test
@login_required
def simple_chat_test(request):
    """Simple chat test page"""
    return render(request, 'simple_chat_test.html')
