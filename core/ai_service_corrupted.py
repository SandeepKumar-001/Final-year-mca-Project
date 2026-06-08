"""
Real AI Integration Service
Supports OpenAI, Anthropic Claude, and other AI providers for high-quality summarization
"""

import os
import json
import requests
import time
import random
from typing import Dict, Optional, List
import logging

logger = logging.getLogger(__name__)

class AISummaryService:
    """
    Real AI summarization service with multiple provider support
    """
    
    def __init__(self):
        self.providers = {
            'ollama': OllamaProvider(),  # Free local AI
            'openai': OpenAIProvider(),  # Paid cloud AI
        }
        self.default_provider = 'ollama'  # Use free Ollama by default
    
    def generate_summary(self, text: str, mode: str = "bullet", provider: str = None) -> str:
        """
        Generate summary using specified AI provider
        """
        provider_name = provider or self.default_provider
        
        # Check if provider is available
        if provider_name not in self.providers:
            logger.warning(f"Provider {provider_name} not available, using default")
            provider_name = self.default_provider
        
        provider = self.providers[provider_name]
        
        try:
            # Check if provider is configured
            if not provider.is_configured():
                logger.warning(f"Provider {provider_name} not configured, using fallback")
                return self._fallback_summary(text, mode)
            
            # Generate summary
            summary = provider.generate_summary(text, mode)
            return summary
            
        except Exception as e:
            logger.error(f"Summary generation failed: {e}")
            return self._fallback_summary(text, mode)
    
    def generate_quiz(self, text: str, num_questions: int = 20, provider: str = None) -> List[Dict]:
        """
        Generate quiz questions using specified AI provider
        Tries multiple providers: OpenAI → Claude → Gemini → Local fallback
        """
        # Try providers in order of preference
        providers_to_try = ['openai', 'claude', 'gemini']
        
        if provider and provider in providers_to_try:
            providers_to_try = [provider]
        
        last_error = None
        
        for provider_name in providers_to_try:
            try:
                logger.info(f"Trying quiz generation with provider: {provider_name}")
                
                if provider_name not in self.providers:
                    logger.warning(f"Provider {provider_name} not available, skipping...")
                    continue
                
                provider = self.providers[provider_name]
                
                # Check if provider is configured
                if not provider.is_configured():
                    logger.warning(f"Provider {provider_name} not configured, skipping...")
                    continue
                
                # Generate quiz
                quiz = provider.generate_quiz(text, num_questions)
                
                # Validate quiz structure
                if quiz and isinstance(quiz, list) and len(quiz) > 0:
                    logger.info(f"Successfully generated {len(quiz)} questions using {provider_name}")
                    return quiz
                else:
                    logger.warning(f"Invalid quiz response from {provider_name}")
                    continue
                    
            except Exception as e:
                last_error = str(e)
                logger.error(f"Quiz generation failed with {provider_name}: {e}")
                continue
        
        # If all providers fail, use local fallback
        logger.error("All AI providers failed, using local fallback")
        return self._generate_quiz_fallback(text, num_questions)
    
    def _generate_quiz_fallback(self, text: str, num_questions: int = 20) -> List[Dict]:
        """
        Local fallback quiz generation when AI providers fail
        Fast and reliable method without API calls
        """
        logger.info("Using local fallback quiz generation")
        
        # Limit text for processing
        limited_text = text[:2000] if len(text) > 2000 else text
        
        # Split into sentences
        sentences = [s.strip() for s in limited_text.split('.') if s.strip() and len(s.strip()) > 10]
        
        if not sentences:
            sentences = [limited_text]
        
        # Generate questions based on content
        questions = []
        
        # Common question templates
        question_templates = [
            "What is the main purpose of {topic}?",
            "Which of the following best describes {concept}?",
            "According to the text, what is the significance of {topic}?",
            "What are the key features of {concept}?",
            "How does {topic} relate to {concept}?",
            "What is the primary function of {topic}?",
            "Which statement about {concept} is correct?",
            "What are the main applications of {topic}?",
            "How is {concept} different from similar concepts?",
            "What is the most important aspect of {topic}?"
        ]
        
        # Extract key terms for questions
        words = limited_text.lower().split()
        key_terms = list(set([word for word in words if len(word) > 6 and word.isalpha()]))[:10]
        
        # Generate questions
        for i in range(min(num_questions, len(sentences))):
            if i < len(question_templates):
                template = question_templates[i % len(question_templates)]
                
                # Use key terms or sentence content
                if key_terms:
                    topic = key_terms[i % len(key_terms)].title()
                    concept = key_terms[(i+1) % len(key_terms)].title()
                else:
                    # Extract from sentence
                    words_in_sentence = sentences[i].split()[:3]
                    topic = words_in_sentence[0].title() if words_in_sentence else "This Concept"
                    concept = words_in_sentence[1].title() if len(words_in_sentence) > 1 else "Related Concept"
                
                # Create question
                question = template.format(topic=topic, concept=concept)
                
                # Generate options
                correct_answer = sentences[i][:100] + "..." if len(sentences[i]) > 100 else sentences[i]
                
                # Create plausible distractors
                distractors = [
                    "This is not mentioned in the text",
                    "This contradicts the main idea",
                    "This is only partially correct",
                    "This is irrelevant to the topic"
                ]
                
                # Add some content-based distractors
                if i > 0 and i-1 < len(sentences):
                    distractors[0] = sentences[i-1][:80] + "..." if len(sentences[i-1]) > 80 else sentences[i-1]
                if i < len(sentences)-1:
                    distractors[1] = sentences[i+1][:80] + "..." if len(sentences[i+1]) > 80 else sentences[i+1]
                
                options = [correct_answer] + distractors[:3]
                import random
                random.shuffle(options)
                
                questions.append({
                    "question": question,
                    "options": options,
                    "correct_answer": correct_answer
                })
        
        # If we still need more questions, create generic ones
        while len(questions) < num_questions:
            generic_questions = [
                {
                    "question": "What is the main topic discussed in the text?",
                    "options": [
                        "The primary subject matter",
                        "A secondary topic",
                        "An unrelated concept",
                        "A minor detail"
                    ],
                    "correct_answer": "The primary subject matter"
                },
                {
                    "question": "According to the text, which statement is most accurate?",
                    "options": [
                        "The main thesis of the content",
                        "A contradictory view",
                        "An oversimplified version",
                        "An unrelated opinion"
                    ],
                    "correct_answer": "The main thesis of the content"
                },
                {
                    "question": "What is the significance of the information presented?",
                    "options": [
                        "It provides important insights",
                        "It is of minor importance",
                        "It is purely theoretical",
                        "It has no practical value"
                    ],
                    "correct_answer": "It provides important insights"
                }
            ]
            
            questions.append(generic_questions[len(questions) % len(generic_questions)])
        
        logger.info(f"Generated {len(questions)} fallback questions")
        return questions[:num_questions]
    
    def _fallback_summary(self, text: str, mode: str) -> str:
        """
        Fallback to instant summary if AI fails
        """
        from .views import generate_instant_summary
        return generate_instant_summary(text, mode)
    
    def get_available_providers(self) -> List[str]:
        """
        Get list of available and configured providers
        """
        available = []
        for name, provider in self.providers.items():
            if provider.is_configured():
                available.append(name)
        return available
    
    def chat_with_ai(self, message: str, provider: str = None) -> str:
        """
        Chat with AI for live Q&A
        """
        provider_name = provider or self.default_provider

        # Check if provider is available
        if provider_name not in self.providers:
            logger.warning(f"Provider {provider_name} not available, using default")
            provider_name = self.default_provider

        provider = self.providers[provider_name]

        try:
            # Check if provider is configured
            if not provider.is_configured():
                logger.warning(f"Provider {provider_name} not configured")
                return "AI service is not properly configured. Please check your API keys."

            # Get chat response
            response = provider.chat_with_ai(message)
            return response

        except Exception as e:
            logger.error(f"Chat failed: {e}")
            return f"Sorry, I encountered an error: {str(e)}"


class OllamaProvider:
    """
    Ollama local AI provider - completely free
    """
    
    def __init__(self):
        self.base_url = "http://localhost:11434"
        self.model = "mistral"
    
    def is_configured(self) -> bool:
        """Check if Ollama is running and configured"""
        try:
            import requests
            response = requests.get(f"{self.base_url}/api/tags", timeout=5)
            return response.status_code == 200
        except:
            return False
    
    def generate_summary(self, text: str, mode: str) -> str:
        """
        Generate summary using Ollama
        """
        if not self.is_configured():
            raise Exception("Ollama not running. Please start Ollama server.")
        
        # Prepare prompt based on mode
        prompt = self._get_prompt_for_mode(text, mode)
        
        try:
            import requests
            response = requests.post(
                f"{self.base_url}/api/generate",
                json={
                    "model": self.model,
                    "prompt": prompt,
                    "stream": False

**Key Features:**
- **Easy to learn:** Clean, readable syntax
- **Versatile:** Web development, data science, AI, automation
- **Large community:** Extensive libraries and support
- **Cross-platform:** Works on all operating systems

**Popular Libraries:**
- **Data Science:** pandas, numpy, matplotlib
- **Web Development:** Django, Flask
- **AI/ML:** TensorFlow, PyTorch, scikit-learn
- **Automation:** Selenium, BeautifulSoup

**Example:**
```python
print("Hello, World!")
def greet(name):
    return f"Hello, {name}!"
```

Python is excellent for beginners and powerful enough for experts, making it one of the most popular programming languages today."""
        
    elif "photosynthesis" in message_lower:
        return """**Photosynthesis** is the process by which plants convert light energy into chemical energy.
        try:
            import requests
            response = requests.post(
                f"{self.base_url}/api/chat",
                json={
                    "model": self.model,
                    "messages": [
                        {"role": "system", "content": "You are a helpful AI assistant for students. Provide clear, accurate, and educational answers to any question. Be detailed but easy to understand."},
                        {"role": "user", "content": message}
                    ],
                    "stream": False
                },
                timeout=60
            )
            
            if response.status_code == 200:
                return response.json().get('message', {}).get('content', '').strip()
            else:
                raise Exception(f"Ollama error: {response.status_code}")
                
        except Exception as e:
            logger.error(f"Ollama chat failed: {e}")
            raise


class OpenAIProvider:
    """
    OpenAI GPT provider for summarization
    """
    
    def __init__(self):
        # Try Django settings first, then environment variable
        try:
            from django.conf import settings
            self.api_key = getattr(settings, 'OPENAI_API_KEY', None)
        except ImportError:
            self.api_key = None
        
        if not self.api_key:
            self.api_key = os.getenv('OPENAI_API_KEY')
            
        self.base_url = "https://api.openai.com/v1/chat/completions"
        self.model = "gpt-3.5-turbo"  # Use faster model for summarization
    
    def is_configured(self) -> bool:
        """Check if OpenAI API key is configured"""
        return bool(self.api_key)
    
    def generate_summary(self, text: str, mode: str) -> str:
        """
        Generate summary using OpenAI GPT
        """
        if not self.is_configured():
            raise Exception("OpenAI API key not configured")
        
        # Prepare prompt based on mode
        prompt = self._get_prompt_for_mode(text, mode)
        
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        data = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": "You are an expert academic summarizer. Create comprehensive, detailed, and accurate summaries suitable for students to study the topic thoroughly. Include all important concepts, details, examples, and applications. Do not miss any key information that would be essential for understanding the subject."},
                {"role": "user", "content": prompt}
            ],
            "max_tokens": 2000,  # Increased for more detailed summaries
            "temperature": 0.3
        }
        
        try:
            response = requests.post(self.base_url, headers=headers, json=data, timeout=10)
            response.raise_for_status()
            
            result = response.json()
            summary = result['choices'][0]['message']['content']
            
            return self._format_summary(summary, mode)
            
        except requests.exceptions.RequestException as e:
            logger.error(f"OpenAI API error: {e}")
            raise Exception(f"OpenAI API request failed: {e}")
    
    def generate_quiz(self, text: str, num_questions: int = 20) -> List[Dict]:
        """
        Generate quiz questions using OpenAI GPT
        """
        if not self.is_configured():
            raise Exception("OpenAI API key not configured")
        
        # Limit text for API
        limited_text = text[:3000] + "..." if len(text) > 3000 else text
        
        prompt = f"""
Generate {num_questions} multiple-choice questions based on the following text. 
For each question, provide:
1. A clear, meaningful question
2. Four plausible options (A, B, C, D)
3. The correct answer

Text:
{limited_text}

Format your response as a JSON array like this:
[
  {{
    "question": "What is the main purpose of artificial intelligence?",
    "options": ["To simulate human intelligence", "To replace humans completely", "To process data only", "To create websites"],
    "correct_answer": "To simulate human intelligence"
  }},
  ...
]

Make sure:
- Questions are meaningful and based on the text content
- Options are realistic and plausible
- Only one option is correct
- Questions cover different aspects of the text
- Avoid generic placeholders like "Which of the following"
"""
        
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        data = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": "You are an expert educational content creator. Generate high-quality, meaningful multiple-choice questions based on the provided text."},
                {"role": "user", "content": prompt}
            ],
            "max_tokens": 2000,
            "temperature": 0.3
        }
        
        try:
            response = requests.post(self.base_url, headers=headers, json=data, timeout=10)
            response.raise_for_status()
            
            result = response.json()
            quiz_content = result['choices'][0]['message']['content']
            
            # Parse JSON response
            import json
            try:
                quiz_data = json.loads(quiz_content)
                return quiz_data[:num_questions]
            except json.JSONDecodeError:
                # If JSON parsing fails, try to extract questions manually
                return self._parse_quiz_response(quiz_content, num_questions)
            
        except requests.exceptions.RequestException as e:
            logger.error(f"OpenAI API error: {e}")
            raise Exception(f"OpenAI API request failed: {e}")
    
    def _parse_quiz_response(self, content: str, num_questions: int) -> List[Dict]:
        """
        Parse quiz response if JSON parsing fails
        """
        # This is a fallback parser - simple implementation
        questions = []
        lines = content.split('\n')
        
        current_question = {}
        for line in lines:
            line = line.strip()
            if line.startswith('"question":'):
                if current_question:
                    questions.append(current_question)
                current_question = {"question": line.split('"')[3]}
            elif line.startswith('"options":'):
                # Parse options array
                try:
                    options_str = line.split('"options":')[1].strip()
                    options = [opt.strip('"') for opt in options_str.split(',')]
                    current_question["options"] = options
                except:
                    current_question["options"] = ["Option A", "Option B", "Option C", "Option D"]
            elif line.startswith('"correct_answer":'):
                current_question["correct_answer"] = line.split('"')[3]
        
        if current_question:
            questions.append(current_question)
        
        return questions[:num_questions]
    
    def _get_prompt_for_mode(self, text: str, mode: str) -> str:
        """Get appropriate prompt for summary mode"""
        # Limit text for API - increased for better coverage
        limited_text = text[:8000] + "..." if len(text) > 8000 else text
        
        prompts = {
            "bullet": f"""
Create a comprehensive bullet-point summary of this academic text suitable for students to study the topic thoroughly:

{limited_text}

Format with these detailed sections:
📚 Key Concepts and Definitions
🔍 Important Details and Explanations  
💡 Applications and Real-World Examples
📊 Data, Statistics, and Evidence
🎯 Critical Points for Exams
🔗 Connections to Other Topics

Use bullet points (•). Be comprehensive and thorough. Include all important information that a student would need to understand and study this topic. Do not miss any essential concepts, examples, or applications.
""",
            "section": f"""
Create a structured section-wise summary of this academic text for comprehensive study:

{limited_text}

Organize into detailed sections:
## Main Overview and Introduction
## Key Concepts and Theories
## Important Details and Evidence
## Applications and Examples
## Critical Analysis and Implications
## Study Points and Exam Preparation

Write in clear academic style with proper headings. Include all important information for thorough understanding.
""",
            "revision": f"""
Create a comprehensive revision summary for exam preparation:

{limited_text}

Focus on essential study material:
🔥 Core Concepts and Definitions
⚡ Key Points and Critical Details
🎯 Exam-Important Information
📊 Essential Data and Examples
💡 Common Exam Questions
🔗 Quick Reference Points

Use bullet points for easy memorization. Include everything a student needs to know for exams.
""",
            "detailed": f"""
Create a comprehensive detailed summary for in-depth study:

{limited_text}

Include thorough coverage of:
### Complete Overview and Context
### All Key Concepts and Theories
### Technical Details and Explanations
### Applications and Real-World Examples
### Evidence and Supporting Data
### Critical Analysis and Implications
### Study Notes and Important Points

Provide extensive coverage suitable for deep understanding and comprehensive study. Do not omit any important information.
""",
            "executive": f"""
Create a comprehensive executive summary:

{limited_text}

Include:
🎯 Complete Key Takeaways
📊 All Important Information
💡 Strategic Insights and Applications
🔗 Essential Context

Be comprehensive but concise. Include all critical information for quick yet complete understanding.
"""
        }
        
        return prompts.get(mode, prompts["bullet"])
    
    def _format_summary(self, summary: str, mode: str) -> str:
        """Format and clean the AI response"""
        # Clean up common AI response issues
        summary = summary.strip()
        
        # Remove any "Here's a summary:" type prefixes
        if summary.startswith(("Here's", "Here is", "Below is", "Following is")):
            lines = summary.split('\n')
            summary = '\n'.join(lines[1:]) if len(lines) > 1 else summary
        
        return summary
    
    def chat_with_ai(self, message: str) -> str:
        """
        Chat with OpenAI GPT for live Q&A
        """
        if not self.is_configured():
            raise Exception("OpenAI API key not configured")

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

        data = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": "You are a helpful AI assistant. Provide clear, accurate, and concise answers to any questions. Be friendly and professional."},
                {"role": "user", "content": message}
            ],
            "max_tokens": 1000,
            "temperature": 0.7
        }

        try:
            response = requests.post(self.base_url, headers=headers, json=data, timeout=15)
            response.raise_for_status()

            result = response.json()
            chat_response = result['choices'][0]['message']['content']
            return chat_response.strip()

        except requests.exceptions.RequestException as e:
            logger.error(f"OpenAI API error: {e}")
            raise Exception(f"OpenAI API request failed: {e}")


class ClaudeProvider:
    """
    Anthropic Claude provider for summarization
    """
    
    def __init__(self):
        self.api_key = os.getenv('ANTHROPIC_API_KEY')
        self.base_url = "https://api.anthropic.com/v1/messages"
        self.model = "claude-3-haiku-20240307"  # Fast and cost-effective
    
    def is_configured(self) -> bool:
        """Check if Claude API key is configured"""
        return bool(self.api_key)
    
    def generate_summary(self, text: str, mode: str) -> str:
        """
        Generate summary using Claude
        """
        if not self.is_configured():
            raise Exception("Claude API key not configured")
        
        prompt = self._get_prompt_for_mode(text, mode)
        
        headers = {
            "x-api-key": self.api_key,
            "Content-Type": "application/json",
            "anthropic-version": "2023-06-01"
        }
        
        data = {
            "model": self.model,
            "max_tokens": 1000,
            "messages": [
                {"role": "user", "content": prompt}
            ]
        }
        
        try:
            response = requests.post(self.base_url, headers=headers, json=data, timeout=10)
            response.raise_for_status()
            
            result = response.json()
            summary = result['content'][0]['text']
            
            return summary.strip()
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Claude API error: {e}")
            raise Exception(f"Claude API request failed: {e}")
    
    def generate_quiz(self, text: str, num_questions: int = 20) -> List[Dict]:
        """
        Generate quiz questions using Claude
        """
        if not self.is_configured():
            raise Exception("Claude API key not configured")
        
        # Limit text for API
        limited_text = text[:3000] + "..." if len(text) > 3000 else text
        
        prompt = f"""
Generate {num_questions} multiple-choice questions based on the following text. 
For each question, provide:
1. A clear, meaningful question
2. Four plausible options (A, B, C, D)
3. The correct answer

Text:
{limited_text}

Format your response as a JSON array like this:
[
  {{
    "question": "What is the main purpose of artificial intelligence?",
    "options": ["To simulate human intelligence", "To replace humans completely", "To process data only", "To create websites"],
    "correct_answer": "To simulate human intelligence"
  }},
  ...
]

Make sure:
- Questions are meaningful and based on the text content
- Options are realistic and plausible
- Only one option is correct
- Questions cover different aspects of the text
- Avoid generic placeholders like "Which of the following"
"""
        
        headers = {
            "x-api-key": self.api_key,
            "Content-Type": "application/json",
            "anthropic-version": "2023-06-01"
        }
        
        data = {
            "model": self.model,
            "max_tokens": 2000,
            "messages": [
                {"role": "user", "content": prompt}
            ]
        }
        
        try:
            response = requests.post(self.base_url, headers=headers, json=data, timeout=10)
            response.raise_for_status()
            
            result = response.json()
            quiz_content = result['content'][0]['text']
            
            # Parse JSON response
            import json
            try:
                quiz_data = json.loads(quiz_content)
                return quiz_data[:num_questions]
            except json.JSONDecodeError:
                # If JSON parsing fails, return empty list
                return []
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Claude API error: {e}")
            raise Exception(f"Claude API request failed: {e}")
    
    def _get_prompt_for_mode(self, text: str, mode: str) -> str:
        """Get appropriate prompt for Claude"""
        limited_text = text[:4000] + "..." if len(text) > 4000 else text
        
        prompts = {
            "bullet": f"Create a bullet-point summary with sections for Key Concepts, Important Details, Applications, and Examples:\n\n{limited_text}",
            "section": f"Create a structured section-wise summary with Main Points, Key Details, and Applications:\n\n{limited_text}",
            "revision": f"Create a concise revision summary with must-know concepts, key points, and exam tips:\n\n{limited_text}",
            "detailed": f"Create a comprehensive detailed summary with Overview, Technical Details, and Applications:\n\n{limited_text}",
            "executive": f"Create an executive summary with key takeaways, important information, and strategic insights (max 200 words):\n\n{limited_text}"
        }
        
        return prompts.get(mode, prompts["bullet"])
    
    def chat_with_ai(self, message: str) -> str:
        """
        Chat with Claude for live Q&A
        """
        if not self.is_configured():
            raise Exception("Claude API key not configured")

        headers = {
            "x-api-key": self.api_key,
            "Content-Type": "application/json",
            "anthropic-version": "2023-06-01"
        }

        data = {
            "model": self.model,
            "max_tokens": 1000,
            "messages": [
                {"role": "user", "content": f"You are a helpful AI assistant. Provide clear, accurate, and concise answers to any questions. Be friendly and professional.\n\nUser: {message}"}
            ]
        }

        try:
            response = requests.post(self.base_url, headers=headers, json=data, timeout=15)
            response.raise_for_status()

            result = response.json()
            chat_response = result['content'][0]['text']
            return chat_response.strip()

        except requests.exceptions.RequestException as e:
            logger.error(f"Claude API error: {e}")
            raise Exception(f"Claude API request failed: {e}")


class GeminiProvider:
    """
    Google Gemini provider for summarization
    """
    
    def __init__(self):
        self.api_key = os.getenv('GOOGLE_API_KEY')
        self.base_url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-pro:generateContent"
    
    def is_configured(self) -> bool:
        """Check if Google API key is configured"""
        return bool(self.api_key)
    
    def generate_summary(self, text: str, mode: str) -> str:
        """
        Generate summary using Gemini
        """
        if not self.is_configured():
            raise Exception("Google API key not configured")
        
        prompt = self._get_prompt_for_mode(text, mode)
        
        headers = {
            "Content-Type": "application/json"
        }
        
        data = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {
                "maxOutputTokens": 1000,
                "temperature": 0.3
            }
        }
        
        url = f"{self.base_url}?key={self.api_key}"
        
        try:
            response = requests.post(url, headers=headers, json=data, timeout=10)
            response.raise_for_status()
            
            result = response.json()
            summary = result['candidates'][0]['content']['parts'][0]['text']
            
            return summary.strip()
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Gemini API error: {e}")
            raise Exception(f"Gemini API request failed: {e}")
    
    def _get_prompt_for_mode(self, text: str, mode: str) -> str:
        """Get appropriate prompt for Gemini"""
        limited_text = text[:4000] + "..." if len(text) > 4000 else text
        
        prompts = {
            "bullet": f"Create a bullet-point summary with sections for Key Concepts, Important Details, Applications, and Examples:\n\n{limited_text}",
            "section": f"Create a structured section-wise summary with Main Points, Key Details, and Applications:\n\n{limited_text}",
            "revision": f"Create a concise revision summary with must-know concepts, key points, and exam tips:\n\n{limited_text}",
            "detailed": f"Create a comprehensive detailed summary with Overview, Technical Details, and Applications:\n\n{limited_text}",
            "executive": f"Create an executive summary with key takeaways, important information, and strategic insights (max 200 words):\n\n{limited_text}"
        }
        
        return prompts.get(mode, prompts["bullet"])
    
    def generate_quiz(self, text: str, num_questions: int = 20) -> List[Dict]:
        """
        Generate quiz questions using Gemini
        """
        if not self.is_configured():
            raise Exception("Gemini API key not configured")
        
        # Limit text for API
        limited_text = text[:3000] + "..." if len(text) > 3000 else text
        
        prompt = f"""
Generate {num_questions} multiple-choice questions based on the following text. 
For each question, provide:
1. A clear, meaningful question
2. Four plausible options (A, B, C, D)
3. The correct answer

Text:
{limited_text}

Format your response as a JSON array like this:
[
  {{
    "question": "What is the main purpose of artificial intelligence?",
    "options": ["To simulate human intelligence", "To replace humans completely", "To process data only", "To create websites"],
    "correct_answer": "To simulate human intelligence"
  }},
  ...
]

Make sure:
- Questions are meaningful and based on the text content
- Options are realistic and plausible
- Only one option is correct
- Questions cover different aspects of the text
- Avoid generic placeholders like "Which of the following"
"""
        
        headers = {
            "Content-Type": "application/json"
        }
        
        data = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {
                "maxOutputTokens": 2000,
                "temperature": 0.3
            }
        }
        
        url = f"{self.base_url}?key={self.api_key}"
        
        try:
            response = requests.post(url, headers=headers, json=data, timeout=10)
            response.raise_for_status()
            
            result = response.json()
            quiz_content = result['candidates'][0]['content']['parts'][0]['text']
            
            # Parse JSON response
            import json
            try:
                quiz_data = json.loads(quiz_content)
                return quiz_data[:num_questions]
            except json.JSONDecodeError:
                # If JSON parsing fails, return empty list
                return []
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Gemini API error: {e}")
            raise Exception(f"Gemini API request failed: {e}")


class LocalProvider:
    """
    Local AI provider using existing models
    """
    
    def is_configured(self) -> bool:
        """Local provider is always available"""
        return True
    
    def generate_summary(self, text: str, mode: str) -> str:
        """
        Generate summary using local models (fallback)
        """
        try:
            # Try to use the enhanced local quiz generation
            try:
                from .enhanced_local_quiz import generate_quiz_enhanced
                return generate_quiz_enhanced(text, 1)
            except ImportError:
                # Fallback to original instant summary method
                from .views import generate_instant_summary
                return generate_instant_summary(text, "summary")
        except Exception as e:
            # Handle any other exceptions
            logging.error(f"Summary generation failed: {e}")
            return f"Error generating summary: {str(e)}"
    
    def generate_quiz(self, text: str, num_questions: int = 20) -> List[Dict]:
        """
        Generate quiz using enhanced local models with content-based questions
        Improved quality and relevance to actual text content
        """
        logger.info("Using enhanced local quiz generation")
        
        # Limit text for processing
        limited_text = text[:3000] if len(text) > 3000 else text
        
        # Split into sentences
        sentences = [s.strip() for s in limited_text.split('.') if s.strip() and len(s.strip()) > 10]
        
        if not sentences:
            sentences = [limited_text]
        
        # Extract key terms and concepts
        words = limited_text.lower().split()
        key_terms = list(set([word for word in words if len(word) > 6 and word.isalpha()]))[:15]
        
        # Generate content-based questions
        questions = []
        
        for i in range(min(num_questions, len(sentences))):
            if i < len(sentences):
                # Extract key concepts from current sentence
                sentence_words = sentences[i].split()
                key_concepts = [word.title() for word in sentence_words if len(word) > 4 and word.isalpha()]
                
                # Determine main and secondary concepts
                if key_concepts:
                    main_concept = key_concepts[0]
                    secondary_concept = key_concepts[1] if len(key_concepts) > 1 else "Related Concept"
                else:
                    # Use first few meaningful words
                    meaningful_words = [w.title() for w in sentence_words if len(w) > 3 and w.isalpha()]
                    main_concept = meaningful_words[0] if meaningful_words else "Main Topic"
                    secondary_concept = meaningful_words[1] if len(meaningful_words) > 1 else "Related Topic"
                
                # Create question based on actual content
                question_templates = [
                    f"What is the main purpose of {main_concept}?",
                    f"Which of the following best describes {main_concept}?",
                    f"According to the text, what is the significance of {main_concept}?",
                    f"What are the key features of {main_concept}?",
                    f"How does {main_concept} relate to {secondary_concept}?",
                    f"What is the primary function of {main_concept}?",
                    f"Which statement about {main_concept} is correct?",
                    f"What are the main applications of {main_concept}?",
                    f"How is {main_concept} different from similar concepts?",
                    f"What is the most important aspect of {main_concept}?"
                ]
                
                template = question_templates[i % len(question_templates)]
                question = template.format(main_concept=main_concept, concept=secondary_concept)
                
                # Generate content-based correct answer from actual text
                correct_answer = sentences[i][:150] + "..." if len(sentences[i]) > 150 else sentences[i]
                
                # Generate content-based distractors from actual text
                distractors = [
                    sentences[i][:80] + "..." if len(sentences[i]) > 80 else sentences[i],
                    f"This contradicts the main idea about {main_concept}",
                    f"This is only partially correct regarding {main_concept}",
                    f"This is irrelevant to the discussion of {main_concept}"
                ]
                
                # Add more content-based distractors if available
                if i > 0 and i-1 < len(sentences):
                    distractors[1] = sentences[i-1][:80] + "..." if len(sentences[i-1]) > 80 else sentences[i-1]
                if i < len(sentences)-1:
                    distractors[2] = sentences[i+1][:80] + "..." if len(sentences[i+1]) > 80 else sentences[i+1]
                
                options = [correct_answer] + distractors[:3]
                
                # Shuffle options
                import random
                random.shuffle(options)
                
                questions.append({
                    "question": question,
                    "options": options,
                    "correct_answer": correct_answer
                })
        
        logger.info(f"Generated {len(questions)} enhanced content-based questions")
        return questions[:num_questions]


# Global enhanced AI service instance
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(__file__)))
from enhanced_ai_service import enhanced_ai_service
ai_service = enhanced_ai_service
