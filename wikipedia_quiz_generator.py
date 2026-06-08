"""
Wikipedia Quiz Generator
"""

import requests
import random
from typing import List, Dict

class WikipediaQuizGenerator:
    """Generate quiz questions from Wikipedia API"""
    
    def __init__(self):
        self.base_url = "https://en.wikipedia.org/api/rest_v1"
        self.headers = {
            'User-Agent': 'AdaptiveTutor/1.0 (Educational Quiz Generator)'
        }
    
    def generate_quiz_from_topic(self, topic: str, num_questions: int = 10) -> List[Dict]:
        """Generate quiz questions from Wikipedia topic"""
        try:
            # Search for the topic
            search_url = f"{self.base_url}/page/summary/{topic}"
            response = requests.get(search_url, headers=self.headers)
            
            if response.status_code == 200:
                data = response.json()
                content = data.get('extract', '')
                
                if content:
                    return self._generate_questions_from_content(content, num_questions)
            
            # Fallback to generic questions
            return self._generate_fallback_questions(num_questions)
            
        except Exception as e:
            print(f"Wikipedia quiz generation failed: {e}")
            return self._generate_fallback_questions(num_questions)
    
    def _generate_questions_from_content(self, content: str, num_questions: int) -> List[Dict]:
        """Generate questions from Wikipedia content"""
        questions = []
        
        # Simple question generation based on content
        sentences = content.split('.')
        sentences = [s.strip() for s in sentences if len(s.strip()) > 20]
        
        for i in range(min(num_questions, len(sentences))):
            sentence = sentences[i % len(sentences)]
            question = self._create_question_from_sentence(sentence)
            if question:
                questions.append(question)
        
        return questions[:num_questions]
    
    def _create_question_from_sentence(self, sentence: str) -> Dict:
        """Create a question from a sentence"""
        words = sentence.split()
        if len(words) < 5:
            return None
        
        # Simple question generation
        question_text = f"Based on the following information: '{sentence[:50]}...' What is the main topic?"
        
        options = [
            sentence.split()[0] if sentence.split() else "Option A",
            "Alternative Option B",
            "Alternative Option C", 
            "Alternative Option D"
        ]
        
        random.shuffle(options)
        correct_answer = chr(65 + options.index(sentence.split()[0] if sentence.split() else "Option A"))
        
        return {
            'question': question_text,
            'options': {
                'A': options[0],
                'B': options[1],
                'C': options[2],
                'D': options[3]
            },
            'correct_answer': correct_answer
        }
    
    def _generate_fallback_questions(self, num_questions: int) -> List[Dict]:
        """Generate fallback questions"""
        questions = []
        
        fallback_data = [
            {
                'question': "What is the primary purpose of machine learning?",
                'options': {
                    'A': 'To enable computers to learn from data',
                    'B': 'To create websites',
                    'C': 'To manage databases',
                    'D': 'To design user interfaces'
                },
                'correct_answer': 'A'
            },
            {
                'question': "Which programming language is commonly used for data science?",
                'options': {
                    'A': 'HTML',
                    'B': 'Python',
                    'C': 'CSS',
                    'D': 'JavaScript'
                },
                'correct_answer': 'B'
            },
            {
                'question': "What does AI stand for?",
                'options': {
                    'A': 'Automated Intelligence',
                    'B': 'Artificial Intelligence',
                    'C': 'Advanced Integration',
                    'D': 'Algorithmic Interface'
                },
                'correct_answer': 'B'
            }
        ]
        
        for i in range(num_questions):
            questions.append(fallback_data[i % len(fallback_data)].copy())
        
        return questions

# Create instance
wikipedia_quiz_generator = WikipediaQuizGenerator()
