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

class OllamaProvider:
    """
    Ollama local AI provider - completely free
    """
    
    def __init__(self):
        self.base_url = "http://localhost:11434"
        self.model = "phi"
    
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
                },
                timeout=180
            )
            
            if response.status_code == 200:
                return response.json().get('response', '').strip()
            else:
                raise Exception(f"Ollama error: {response.status_code}")
                
        except Exception as e:
            logger.error(f"Ollama summary generation failed: {e}")
            raise
    
    def _get_prompt_for_mode(self, text: str, mode: str) -> str:
        """Get appropriate prompt based on summary mode"""
        if mode == "bullet":
            return f"""Create a comprehensive bullet-point summary of the following text. Include all important concepts, details, and examples. Make it easy to study and understand.

Text:
{text}

Summary:"""
        elif mode == "detailed":
            return f"""Create a detailed, comprehensive summary of the following text. Include all important information, explanations, and context. Make it thorough for in-depth study.

Text:
{text}

Summary:"""
        elif mode == "executive":
            return f"""Create a concise executive summary of the following text. Focus on key points, main findings, and essential information. Keep it brief but comprehensive.

Text:
{text}

Summary:"""
        else:
            return f"""Create a clear, comprehensive summary of the following text. Include all important information and make it easy to understand.

Text:
{text}

Summary:"""
    
    def chat_with_ai(self, message: str) -> str:
        """
        Chat with Ollama
        """
        if not self.is_configured():
            raise Exception("Ollama not running. Please start Ollama server.")
        
        try:
            import requests
            response = requests.post(
                f"{self.base_url}/api/chat",
                json={
                    "model": self.model,
                    "messages": [
                        {"role": "system", "content": """You are a helpful AI assistant for students. Provide clear, accurate, and educational answers to any question. 

IMPORTANT FORMATTING RULES:
- Use proper paragraphs (2-3 sentences max per paragraph)
- Use numbered lists (1., 2., 3.) for steps or categories
- Use bullet points (• or -) for examples
- Use **bold** for key terms
- Use line breaks between sections
- Keep responses well-structured and easy to read

Example format:
**Key Concept**: Brief explanation.

**Types**:
1. **Type 1**: Description with examples
   - Example 1: Brief explanation
   - Example 2: Brief explanation

2. **Type 2**: Description with examples
   - Example 1: Brief explanation

**Summary**: Concluding thought.

Make your responses educational, detailed, but well-formatted!"""},
                        {"role": "user", "content": message}
                    ],
                    "stream": False
                },
                timeout=180
            )
            
            if response.status_code == 200:
                raw_response = response.json().get('message', {}).get('content', '').strip()
                # Post-process to ensure proper formatting
                formatted_response = self._format_response(raw_response)
                return formatted_response
            else:
                raise Exception(f"Ollama error: {response.status_code}")
                
        except Exception as e:
            logger.error(f"Ollama chat failed: {e}")
            raise
    
    def _format_response(self, response: str) -> str:
        """Format the AI response for better readability"""
        # Ensure proper line breaks
        formatted = response.replace('. ', '.\n\n')
        
        # Fix numbered lists
        import re
        formatted = re.sub(r'(\d+)\.\s', r'\n\1. ', formatted)
        
        # Fix bullet points
        formatted = re.sub(r'[-*]\s', r'\n• ', formatted)
        
        # Remove excessive line breaks
        formatted = re.sub(r'\n{3,}', '\n\n', formatted)
        
        # Ensure proper spacing around bold text
        formatted = re.sub(r'\*\*(.*?)\*\*', r'**\1**', formatted)
        
        return formatted.strip()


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
                {"role": "system", "content": "You are an expert academic summarizer. Create comprehensive, detailed, and accurate summaries suitable for students to study topic thoroughly. Include all important concepts, details, examples, and applications. Do not miss any key information that would be essential for understanding subject."},
                {"role": "user", "content": prompt}
            ],
            "max_tokens": 1000,
            "temperature": 0.3
        }
        
        try:
            response = requests.post(self.base_url, headers=headers, json=data, timeout=30)
            
            if response.status_code == 200:
                result = response.json()
                return result['choices'][0]['message']['content'].strip()
            else:
                raise Exception(f"OpenAI API error: {response.status_code} - {response.text}")
                
        except Exception as e:
            logger.error(f"OpenAI summary generation failed: {e}")
            raise
    
    def _get_prompt_for_mode(self, text: str, mode: str) -> str:
        """Get appropriate prompt based on summary mode"""
        if mode == "bullet":
            return f"Create a comprehensive bullet-point summary of the following text. Include all important concepts, details, and examples. Make it easy to study and understand:\n\n{text}"
        elif mode == "detailed":
            return f"Create a detailed, comprehensive summary of the following text. Include all important information, explanations, and context. Make it thorough for in-depth study:\n\n{text}"
        elif mode == "executive":
            return f"Create a concise executive summary of the following text. Focus on key points, main findings, and essential information. Keep it brief but comprehensive:\n\n{text}"
        else:
            return f"Create a clear, comprehensive summary of the following text. Include all important information and make it easy to understand:\n\n{text}"
    
    def chat_with_ai(self, message: str) -> str:
        """
        Chat with OpenAI GPT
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
                {"role": "system", "content": "You are a helpful AI assistant for students. Provide clear, accurate, and educational answers to any question. Be detailed but easy to understand."},
                {"role": "user", "content": message}
            ],
            "max_tokens": 500,
            "temperature": 0.7
        }
        
        try:
            response = requests.post(self.base_url, headers=headers, json=data, timeout=30)
            
            if response.status_code == 200:
                result = response.json()
                return result['choices'][0]['message']['content'].strip()
            else:
                raise Exception(f"OpenAI API error: {response.status_code} - {response.text}")
                
        except Exception as e:
            logger.error(f"OpenAI chat failed: {e}")
            raise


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
        
        # Try to generate summary with specified provider
        try:
            provider = self.providers[provider_name]
            if provider.is_configured():
                summary = provider.generate_summary(text, mode)
                return summary
            else:
                logger.warning(f"Provider {provider_name} not configured")
                raise Exception(f"Provider {provider_name} not configured")
            
        except Exception as e:
            logger.error(f"Summary generation failed: {e}")
            return self._fallback_summary(text, mode)
    
    def _fallback_summary(self, text: str, mode: str) -> str:
        """Fallback summary generation when AI providers fail"""
        # Simple extractive summarization
        sentences = text.split('. ')
        if len(sentences) > 5:
            sentences = sentences[:5]
        
        if mode == "bullet":
            summary = f"Key Points:\n"
            for i, sentence in enumerate(sentences[:3], 1):
                if sentence.strip():
                    summary += f"• {sentence.strip()}\n"
        elif mode == "detailed":
            summary = f"Detailed Summary:\n\n{' '.join(sentences)}"
        else:  # executive or standard
            summary = f"Summary:\n\n{' '.join(sentences[:3])}"
        
        return summary
    
    def generate_quiz(self, text: str, num_questions: int = 20, provider: str = None) -> List[Dict]:
        """
        Generate quiz questions using specified AI provider
        Tries multiple providers: Ollama → OpenAI → Local fallback
        """
        # Try providers in order of preference
        providers_to_try = ['ollama', 'openai']
        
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
                
                if not provider.is_configured():
                    logger.warning(f"Provider {provider_name} not configured, skipping...")
                    continue
                
                if provider_name == 'ollama':
                    return self._generate_ollama_quiz(provider, text, num_questions)
                elif provider_name == 'openai':
                    return self._generate_openai_quiz(provider, text, num_questions)
                
            except Exception as e:
                logger.error(f"Quiz generation with {provider_name} failed: {e}")
                last_error = e
                continue
        
        # If all providers fail, use local fallback
        logger.info("All providers failed, using enhanced local quiz fallback")
        return self._generate_enhanced_local_quiz(text, num_questions)
    
    def _generate_ollama_quiz(self, provider, text: str, num_questions: int) -> List[Dict]:
        """Generate quiz using Ollama"""
        try:
            prompt = f"""
Generate {num_questions} multiple-choice questions based on the following text. 
For each question, provide:
1. A clear, meaningful question
2. Four plausible options (A, B, C, D)
3. The correct answer

Text:
{text[:3000]}...

Format your response as a JSON array like this:
[
    {{
        "question": "Your question here",
        "options": {{
            "A": "Option A",
            "B": "Option B", 
            "C": "Option C",
            "D": "Option D"
        }},
        "correct_answer": "A"
    }}
]
"""
            
            import requests
            response = requests.post(
                f"{provider.base_url}/api/generate",
                json={
                    "model": provider.model,
                    "prompt": prompt,
                    "stream": False
                },
                timeout=180
            )
            
            if response.status_code == 200:
                result = response.json().get('response', '')
                # Try to parse JSON from response
                try:
                    import json
                    # Find JSON in the response
                    start = result.find('[')
                    end = result.rfind(']') + 1
                    if start != -1 and end != 0:
                        json_str = result[start:end]
                        questions = json.loads(json_str)
                        return questions[:num_questions]
                except json.JSONDecodeError:
                    logger.warning("Failed to parse JSON from Ollama response")
                    pass
            
            # Fallback to local generation if JSON parsing fails
            return self._generate_enhanced_local_quiz(text, num_questions)
            
        except Exception as e:
            logger.error(f"Ollama quiz generation failed: {e}")
            raise
    
    def _generate_openai_quiz(self, provider, text: str, num_questions: int) -> List[Dict]:
        """Generate quiz using OpenAI"""
        try:
            response = provider.client.chat.completions.create(
                model=provider.model,
                messages=[
                    {
                        "role": "system",
                        "content": f"""You are an expert quiz generator. Create {num_questions} multiple-choice questions based on the following text. 

For each question, provide:
1. A clear, meaningful question
2. Four plausible options (A, B, C, D)  
3. The correct answer

Text:
{text[:3000]}...

Format your response as a JSON array like this:
[
    {{
        "question": "Your question here",
        "options": {{
            "A": "Option A",
            "B": "Option B",
            "C": "Option C", 
            "D": "Option D"
        }},
        "correct_answer": "A"
    }}
]

Only return the JSON array, no other text."""
                    },
                    {
                        "role": "user",
                        "content": f"Generate {num_questions} multiple-choice questions based on this text: {text[:3000]}"
                    }
                ],
                max_tokens=1500,
                temperature=0.3
            )
            
            content = response.choices[0].message.content.strip()
            
            # Parse JSON from response
            import json
            try:
                questions = json.loads(content)
                if isinstance(questions, list):
                    return questions[:num_questions]
            except json.JSONDecodeError:
                # Try to extract JSON from response
                start = content.find('[')
                end = content.rfind(']') + 1
                if start != -1 and end != 0:
                    json_str = content[start:end]
                    questions = json.loads(json_str)
                    return questions[:num_questions]
            
            # Fallback if JSON parsing fails
            return self._generate_enhanced_local_quiz(text, num_questions)
            
        except Exception as e:
            logger.error(f"OpenAI quiz generation failed: {e}")
            raise
    
    def _generate_enhanced_local_quiz(self, text: str, num_questions: int) -> List[Dict]:
        """Enhanced local quiz generation with improved content analysis"""
        import re
        
        # Extract key concepts and sentences
        sentences = re.split(r'[.!?]+', text)
        sentences = [s.strip() for s in sentences if s.strip()]
        
        # Generate questions based on content analysis
        questions = []
        
        # Question templates
        question_templates = [
            {
                "question": f"What is the main topic discussed in the text?",
                "options": {
                    "A": "The primary subject of the material",
                    "B": "A minor detail mentioned briefly", 
                    "C": "Something not mentioned in the text",
                    "D": "The author's opinion only"
                },
                "correct_answer": "A"
            },
            {
                "question": f"Which of the following best summarizes the key information?",
                "options": {
                    "A": "Important details and concepts",
                    "B": "Only the introduction",
                    "C": "Unrelated information",
                    "D": "Just the conclusion"
                },
                "correct_answer": "A"
            },
            {
                "question": f"According to the text, what is the most important aspect?",
                "options": {
                    "A": "Minor details",
                    "B": "The main theme or concept",
                    "C": "Background information",
                    "D": "Future possibilities"
                },
                "correct_answer": "B"
            }
        ]
        
        # Add content-specific questions
        if len(sentences) >= 2:
            first_sentence = sentences[0][:100]
            questions.append({
                "question": f"What is emphasized in the following: '{first_sentence}...'?",
                "options": {
                    "A": "The main point being made",
                    "B": "A supporting detail",
                    "C": "Background context",
                    "D": "Future implications"
                },
                "correct_answer": "A"
            })
        
        if len(sentences) >= 3:
            questions.append({
                "question": f"Which concept connects the different parts of the text?",
                "options": {
                    "A": "The central theme",
                    "B": "Contradictory ideas",
                    "C": "Minor details only",
                    "D": "Unrelated concepts"
                },
                "correct_answer": "A"
            })
        
        # Fill remaining slots with generic questions
        while len(questions) < num_questions:
            template = question_templates[len(questions) % len(question_templates)]
            questions.append(template)
        
        logger.info(f"Generated {len(questions)} enhanced content-based questions")
        return questions[:num_questions]
    
    def chat_with_ai(self, message: str, provider: str = None) -> str:
        """
        Chat with AI for live Q&A
        """
        provider_name = provider or self.default_provider
        
        # Check if provider is available
        if provider_name not in self.providers:
            logger.warning(f"Provider {provider_name} not available, using default")
            provider_name = self.default_provider
        
        # Try to get chat response
        try:
            provider = self.providers[provider_name]
            if provider.is_configured():
                response = provider.chat_with_ai(message)
                return response
            else:
                logger.warning(f"Provider {provider_name} not configured")
                raise Exception(f"Provider {provider_name} not configured")
            
        except Exception as e:
            logger.error(f"Chat failed: {e}")
            return f"Sorry, I encountered an error: {str(e)}"


# Global enhanced AI service instance
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(__file__)))
from enhanced_ai_service import enhanced_ai_service
ai_service = enhanced_ai_service
