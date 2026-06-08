"""
Enhanced AI Service with Better Content Understanding
Integrates with OpenAI, Claude, and provides intelligent local fallback
"""

import os
import logging
import json
import requests
import time
import random
import re
from typing import Dict, Optional, List, Tuple
from collections import Counter
from wikipedia_quiz_generator import wikipedia_quiz_generator


class OllamaClient:
    """Client for Ollama local AI server"""

    def __init__(self, base_url="http://localhost:11434"):
        self.base_url = base_url

    def chat(self, model: str, messages: List[Dict]) -> str:
        """Chat with Ollama model"""
        try:
            response = requests.post(
                f"{self.base_url}/api/chat",
                json={
                    "model": model,
                    "messages": messages,
                    "stream": False
                },
                timeout=60
            )

            if response.status_code == 200:
                data = response.json()
                return data.get("message", {}).get("content", "")
            else:
                raise Exception(f"Ollama API error: {response.status_code}")

        except Exception as e:
            raise Exception(f"Ollama chat failed: {e}")


class EnhancedAIService:
    def __init__(self):
        self.providers = []
        self._seen_option_sets = set()  # FIX: initialize at class level, not inside loops
        self._last_text_analyzed = ""
        self.setup_providers()

    def setup_providers(self):
        """Setup AI providers in priority order - Ollama first (free), then others"""
        try:
            ollama_client = OllamaClient()
            test_response = ollama_client.chat("phi", [{"role": "user", "content": "test"}])
            if test_response:
                self.providers.append({
                    'name': 'ollama',
                    'client': ollama_client,
                    'model': 'phi'
                })
                logging.info("Ollama provider configured successfully")
        except Exception as e:
            logging.warning(f"Ollama setup failed: {e}")

    # -------------------------------------------------------------------------
    # PUBLIC: Quiz generation
    # -------------------------------------------------------------------------

    def generate_quiz(self, text: str, num_questions: int = 10, use_wikipedia: bool = False) -> List[Dict]:
        """Generate quiz questions using available AI providers or Wikipedia"""
        if use_wikipedia:
            try:
                topic = self._extract_topic_from_text(text)
                return wikipedia_quiz_generator.generate_quiz_from_topic(topic, num_questions)
            except Exception as e:
                logging.error(f"Wikipedia quiz generation failed: {e}")
                return self._generate_local_quiz(text, num_questions)
        else:
            return self._generate_local_quiz(text, num_questions)

    def _generate_local_quiz(self, text: str, num_questions: int) -> List[Dict]:
        """Generate quiz using local system with Phi model"""
        if not self.providers:
            logging.warning("No AI providers available, using fallback")
            return self._generate_fallback_quiz(text, num_questions)

        for provider in self.providers:
            try:
                if provider['name'] == 'ollama':
                    return self._generate_enhanced_ollama_quiz(provider, text, num_questions)
            except Exception as e:
                logging.error(f"Ollama quiz generation failed: {e}")
                continue

        return self._generate_fallback_quiz(text, num_questions)

    def _generate_enhanced_ollama_quiz(self, provider: Dict, text: str, num_questions: int) -> List[Dict]:
        """Generate high-quality MCQs using Phi model with realistic distractors"""
        try:
            self._last_text_analyzed = text

            if len(text) > 2000:
                sentences = text.split('.')
                key_sentences = sentences[:15]
                truncated_text = '. '.join(key_sentences) + '.'
                logging.info(f"Text truncated from {len(text)} to {len(truncated_text)} characters")
            else:
                truncated_text = text[:1500]

            prompt = f"""You are an expert educational assessment creator. Generate exactly {num_questions} multiple-choice questions based on the provided study notes.

REQUIREMENTS:
1. Generate exactly {num_questions} questions
2. Each question must test concept understanding, not just recall
3. Each question must have exactly 4 options (A, B, C, D)
4. Each question must have exactly 1 correct answer
5. Wrong options (distractors) must be realistic and plausible
6. Questions must be based only on the provided text
7. Avoid duplicate questions
8. Questions should be moderately difficult like real exam questions

CRITICAL: You must respond with ONLY valid JSON. No explanations, no introductions, no markdown formatting.

OUTPUT FORMAT:
[
  {{
    "question": "The question text here",
    "options": {{
      "A": "Option A text",
      "B": "Option B text",
      "C": "Option C text",
      "D": "Option D text"
    }},
    "correct_answer": "A"
  }}
]

STUDY NOTES:
{truncated_text}

Generate exactly {num_questions} high-quality MCQs in the specified JSON format. Start your response immediately with [ and end with ]."""

            response = provider['client'].chat(provider['model'], [
                {"role": "system", "content": "You are an expert educational assessment creator. Always respond with valid JSON only."},
                {"role": "user", "content": prompt}
            ])

            logging.info(f"Phi model response length: {len(response)} characters")
            logging.info(f"Phi model response preview: {response[:200]}...")

            questions = self._parse_quiz_json(response.strip())
            logging.info(f"Parsed {len(questions)} questions from JSON")

            validated_questions = self._validate_quiz_questions(questions, num_questions)
            logging.info(f"Validated {len(validated_questions)} questions")

            return validated_questions

        except Exception as e:
            logging.error(f"Enhanced Ollama quiz generation failed: {e}")
            return self._generate_fallback_quiz(text, num_questions)

    # -------------------------------------------------------------------------
    # FIX: _generate_fallback_quiz was called everywhere but never defined
    # -------------------------------------------------------------------------

    def _generate_fallback_quiz(self, text: str, num_questions: int) -> List[Dict]:
        """Generate fallback quiz questions by detecting topic from text"""
        self._last_text_analyzed = text
        detected_topics = self._detect_topics(text)
        return self._create_advanced_quiz_questions(text, num_questions, detected_topics)

    def _detect_topics(self, text: str) -> List[str]:
        """Detect topics present in the text"""
        text_lower = text.lower()
        topic_keywords = {
            'biology':     ['cell', 'dna', 'protein', 'organism', 'evolution', 'gene', 'mitochondria', 'photosynthesis', 'enzyme'],
            'physics':     ['force', 'energy', 'motion', 'gravity', 'quantum', 'wave', 'electron', 'momentum', 'thermodynamics'],
            'chemistry':   ['molecule', 'atom', 'bond', 'reaction', 'element', 'compound', 'acid', 'base', 'equilibrium'],
            'mathematics': ['equation', 'function', 'derivative', 'integral', 'matrix', 'probability', 'theorem', 'calculus'],
            'technology':  ['algorithm', 'software', 'database', 'network', 'machine learning', 'data', 'computer', 'api'],
            'business':    ['market', 'economy', 'revenue', 'demand', 'supply', 'investment', 'finance', 'strategy'],
            'history':     ['war', 'empire', 'revolution', 'century', 'civilization', 'treaty', 'historical', 'colonial'],
        }

        topic_scores: Dict[str, int] = {}
        for topic, keywords in topic_keywords.items():
            score = sum(1 for kw in keywords if kw in text_lower)
            if score > 0:
                topic_scores[topic] = score

        if not topic_scores:
            return ['general']

        # Return topics sorted by score (best match first)
        return sorted(topic_scores, key=topic_scores.get, reverse=True)

    # -------------------------------------------------------------------------
    # JSON parsing
    # -------------------------------------------------------------------------

    def _parse_quiz_json(self, json_str: str) -> List[Dict]:
        """Parse and validate JSON response from Phi model"""
        try:
            json_str = json_str.strip()

            if json_str.startswith('```json'):
                json_str = json_str[7:]
            if json_str.startswith('```'):
                json_str = json_str[3:]
            if json_str.endswith('```'):
                json_str = json_str[:-3]

            start_idx = json_str.find('[')
            end_idx = json_str.rfind(']') + 1

            if start_idx != -1 and end_idx > start_idx:
                json_candidate = json_str[start_idx:end_idx]
                try:
                    json_array = json.loads(json_candidate)
                    if isinstance(json_array, list):
                        return json_array
                except Exception:
                    pass

            try:
                json_array = json.loads(json_str)
                if isinstance(json_array, list):
                    return json_array
            except Exception:
                pass

            object_pattern = r'\{\s*"question"\s*:\s*"[^"]*"\s*,\s*"options"\s*:\s*\{[^}]*\}\s*,\s*"correct_answer"\s*:\s*"[ABCD]"\s*\}'
            matches = re.findall(object_pattern, json_str, re.DOTALL)
            if matches:
                questions = []
                for match in matches:
                    try:
                        questions.append(json.loads(match))
                    except Exception:
                        continue
                if questions:
                    return questions

            questions = self._extract_questions_from_text(json_str)
            if questions:
                return questions

            logging.error("Could not parse JSON from Phi model response")
            return []

        except Exception as e:
            logging.error(f"Error parsing quiz JSON: {e}")
            return []

    def _extract_questions_from_text(self, text: str) -> List[Dict]:
        """Extract questions from text when JSON parsing fails"""
        try:
            questions = []
            question_pattern = r'question\s*[:\-]\s*([^\n]+?)(?=\n|$)'
            option_pattern = r'([ABCD])\s*[:\.\)]\s*([^\n]+)'
            answer_pattern = r'correct\s+answer\s*[:\-]\s*([ABCD])'

            blocks = re.split(r'\n\s*\n', text)
            for block in blocks:
                try:
                    q_match = re.search(question_pattern, block, re.IGNORECASE)
                    if not q_match:
                        continue
                    question = q_match.group(1).strip()

                    options = {}
                    opt_matches = re.findall(option_pattern, block, re.IGNORECASE)
                    if len(opt_matches) < 4:
                        continue
                    for opt_letter, opt_text in opt_matches:
                        options[opt_letter.upper()] = opt_text.strip()

                    ans_match = re.search(answer_pattern, block, re.IGNORECASE)
                    if not ans_match:
                        continue
                    correct_answer = ans_match.group(1).upper()

                    if len(options) == 4 and correct_answer in options:
                        questions.append({
                            'question': question,
                            'options': options,
                            'correct_answer': correct_answer
                        })
                except Exception:
                    continue

            return questions

        except Exception as e:
            logging.error(f"Error extracting questions from text: {e}")
            return []

    # -------------------------------------------------------------------------
    # Validation
    # -------------------------------------------------------------------------

    def _validate_quiz_questions(self, questions: List[Dict], num_questions: int) -> List[Dict]:
        """Validate and clean quiz questions with enhanced deduplication"""
        validated_questions = []
        seen_questions: set = set()
        seen_concepts: set = set()
        # FIX: reset per-call so stale state from previous calls doesn't bleed in
        self._seen_option_sets = set()

        logging.debug(f"Validating {len(questions)} questions, need {num_questions}")

        for i, q in enumerate(questions[:num_questions]):
            try:
                required_fields = ['question', 'options', 'correct_answer']
                if any(field not in q for field in required_fields):
                    continue

                options = q['options']
                if not isinstance(options, dict) or len(options) != 4:
                    continue
                if any(key not in options for key in ['A', 'B', 'C', 'D']):
                    continue

                correct_answer = q['correct_answer']
                if correct_answer not in ['A', 'B', 'C', 'D']:
                    continue

                question_text = q['question'].strip().lower()
                if question_text in seen_questions:
                    continue

                question_concept = self._extract_question_concept(question_text)
                if question_concept in seen_concepts:
                    continue

                option_texts = [options[key].strip().lower() for key in ['A', 'B', 'C', 'D']]
                if len(set(option_texts)) != 4:
                    continue

                option_set = frozenset(option_texts)
                if option_set in self._seen_option_sets:
                    continue

                seen_questions.add(question_text)
                seen_concepts.add(question_concept)
                self._seen_option_sets.add(option_set)

                validated_questions.append({
                    'question': q['question'].strip(),
                    'options': {key: options[key].strip() for key in ['A', 'B', 'C', 'D']},
                    'correct_answer': correct_answer
                })

            except Exception as e:
                logging.error(f"Error validating question {i}: {e}")
                continue

        logging.debug(f"Validation complete. {len(validated_questions)} questions passed.")

        if len(validated_questions) < num_questions:
            logging.warning(f"Only {len(validated_questions)} valid questions, filling with fallback")
            fallback = self._create_advanced_quiz_questions(
                self._last_text_analyzed,
                num_questions - len(validated_questions),
                self._detect_topics(self._last_text_analyzed)
            )
            validated_questions.extend(fallback)

        return validated_questions[:num_questions]

    def _extract_question_concept(self, question_text: str) -> str:
        """Extract the core concept from a question for similarity detection"""
        question_words = {
            'what', 'which', 'how', 'when', 'where', 'why', 'the', 'a', 'an',
            'is', 'are', 'was', 'were', 'in', 'on', 'at', 'to', 'for', 'of',
            'with', 'by', 'from', 'as', 'that', 'this', 'these', 'those'
        }
        words = re.findall(r'\b[a-zA-Z]{3,}\b', question_text.lower())
        meaningful_words = [w for w in words if w not in question_words]
        if meaningful_words:
            return ' '.join(meaningful_words[:3])
        return question_text[:20]

    # -------------------------------------------------------------------------
    # Advanced quiz question bank
    # -------------------------------------------------------------------------

    def _create_advanced_quiz_questions(self, text: str, num_questions: int, detected_topics: List[str]) -> List[Dict]:
        """Generate advanced, challenging quiz questions with realistic distractors"""
        questions: List[Dict] = []
        primary_topic = detected_topics[0] if detected_topics else 'general'

        topic_generators = {
            'biology':     self._generate_biology_questions,
            'physics':     self._generate_physics_questions,
            'technology':  self._generate_technology_questions,
            'mathematics': self._generate_mathematics_questions,
            'history':     self._generate_history_questions,
            'chemistry':   self._generate_chemistry_questions,
        }

        generator = topic_generators.get(primary_topic, self._generate_general_questions)
        questions = generator(num_questions)

        # Top-up if the bank was smaller than requested
        while len(questions) < num_questions:
            questions.extend(self._generate_general_questions(num_questions - len(questions)))

        return questions[:num_questions]

    def _randomize_questions(self, questions: List[Dict]) -> List[Dict]:
        """Randomize answer option positions for a list of questions"""
        for question in questions:
            if 'options' not in question or 'correct_answer' not in question:
                continue
            correct_key = question['correct_answer']
            correct_value = question['options'][correct_key]
            option_values = list(question['options'].values())
            random.shuffle(option_values)
            new_correct_pos = option_values.index(correct_value)
            new_correct_key = chr(65 + new_correct_pos)
            question['options'] = {chr(65 + i): option_values[i] for i in range(4)}
            question['correct_answer'] = new_correct_key
        return questions

    def _generate_biology_questions(self, num_questions: int) -> List[Dict]:
        questions = [
            {
                "question": "What is the primary function of mitochondria in cells?",
                "options": {"A": "DNA replication", "B": "ATP production", "C": "Protein synthesis", "D": "Cell division"},
                "correct_answer": "B"
            },
            {
                "question": "What process during protein synthesis ensures the correct amino acid sequence?",
                "options": {"A": "DNA replication", "B": "RNA transcription", "C": "Translation of codons by tRNA", "D": "Protein folding"},
                "correct_answer": "C"
            },
            {
                "question": "Which cellular organelle is primarily responsible for protein synthesis?",
                "options": {"A": "Nucleus", "B": "Mitochondria", "C": "Ribosome", "D": "Endoplasmic reticulum"},
                "correct_answer": "C"
            },
            {
                "question": "During which phase of cell division does crossing over occur?",
                "options": {"A": "Prophase I of meiosis", "B": "Metaphase of mitosis", "C": "Anaphase II of meiosis", "D": "Telophase of mitosis"},
                "correct_answer": "A"
            },
            {
                "question": "What is the significance of DNA's double helix structure?",
                "options": {
                    "A": "It allows for complementary base pairing and replication",
                    "B": "It provides structural rigidity to chromosomes",
                    "C": "It enables rapid protein synthesis",
                    "D": "It protects genetic material from enzymes"
                },
                "correct_answer": "A"
            },
            {
                "question": "What mechanism regulates gene expression in prokaryotes?",
                "options": {
                    "A": "Operon system with repressor and operator regions",
                    "B": "Histone modification and chromatin remodeling",
                    "C": "Alternative splicing of pre-mRNA",
                    "D": "RNA interference through siRNA molecules"
                },
                "correct_answer": "A"
            },
            {
                "question": "Which organelle contains its own DNA and ribosomes?",
                "options": {"A": "Golgi apparatus", "B": "Lysosome", "C": "Mitochondria", "D": "Vacuole"},
                "correct_answer": "C"
            },
            {
                "question": "What is the role of the Golgi apparatus in cells?",
                "options": {
                    "A": "Energy production through respiration",
                    "B": "Processing and packaging proteins for secretion",
                    "C": "Synthesizing lipids and steroids",
                    "D": "Breaking down waste materials"
                },
                "correct_answer": "B"
            },
            {
                "question": "What drives the movement of water across a semipermeable membrane?",
                "options": {
                    "A": "Active transport using ATP",
                    "B": "Osmosis due to solute concentration differences",
                    "C": "Facilitated diffusion via protein channels",
                    "D": "Endocytosis of water molecules"
                },
                "correct_answer": "B"
            },
            {
                "question": "What is the end product of glycolysis?",
                "options": {"A": "Acetyl-CoA", "B": "Citric acid", "C": "Pyruvate", "D": "NADH"},
                "correct_answer": "C"
            },
        ]
        return self._randomize_questions(questions[:num_questions])

    def _generate_physics_questions(self, num_questions: int) -> List[Dict]:
        questions = [
            {
                "question": "What is the primary quantum number that determines an electron's energy level?",
                "options": {"A": "Spin quantum number (ms)", "B": "Principal quantum number (n)", "C": "Magnetic quantum number (ml)", "D": "Azimuthal quantum number (l)"},
                "correct_answer": "B"
            },
            {
                "question": "What property of gases is described by Boyle's Law?",
                "options": {
                    "A": "The effect of temperature on pressure",
                    "B": "The relationship between moles and volume",
                    "C": "The direct relationship between temperature and volume",
                    "D": "The inverse relationship between pressure and volume"
                },
                "correct_answer": "D"
            },
            {
                "question": "What is the conservation of momentum principle based on?",
                "options": {"A": "Energy conservation", "B": "Newton's laws of motion", "C": "Thermodynamic principles", "D": "Wave properties"},
                "correct_answer": "B"
            },
            {
                "question": "Which electromagnetic wave has the highest frequency?",
                "options": {"A": "Gamma rays", "B": "X-rays", "C": "Ultraviolet radiation", "D": "Visible light"},
                "correct_answer": "A"
            },
            {
                "question": "What phenomenon demonstrates the wave-particle duality of light?",
                "options": {"A": "Reflection", "B": "Refraction", "C": "Double-slit experiment", "D": "Polarization"},
                "correct_answer": "C"
            },
            {
                "question": "What is the work-energy theorem primarily concerned with?",
                "options": {
                    "A": "The relationship between work done and change in kinetic energy",
                    "B": "The conversion of potential energy to thermal energy",
                    "C": "The conservation of mechanical energy in isolated systems",
                    "D": "The efficiency of energy transformation processes"
                },
                "correct_answer": "A"
            },
            {
                "question": "What is the primary cause of Earth's seasons?",
                "options": {
                    "A": "The tilt of Earth's rotational axis",
                    "B": "Earth's varying distance from the Sun",
                    "C": "The Moon's gravitational influence",
                    "D": "Solar flares and sunspot activity"
                },
                "correct_answer": "A"
            },
            {
                "question": "According to Einstein's special relativity, what remains constant for all observers?",
                "options": {"A": "Time", "B": "Length", "C": "Speed of light", "D": "Mass"},
                "correct_answer": "C"
            },
            {
                "question": "What does Ohm's Law relate?",
                "options": {
                    "A": "Voltage, current, and resistance",
                    "B": "Power, energy, and time",
                    "C": "Charge, capacitance, and voltage",
                    "D": "Magnetic flux and inductance"
                },
                "correct_answer": "A"
            },
            {
                "question": "Which law states that entropy of an isolated system always increases?",
                "options": {
                    "A": "First law of thermodynamics",
                    "B": "Second law of thermodynamics",
                    "C": "Zeroth law of thermodynamics",
                    "D": "Third law of thermodynamics"
                },
                "correct_answer": "B"
            },
        ]
        return self._randomize_questions(questions[:num_questions])

    def _generate_technology_questions(self, num_questions: int) -> List[Dict]:
        questions = [
            {
                "question": "What is the primary difference between supervised and unsupervised machine learning?",
                "options": {
                    "A": "Supervised learning uses labeled training data while unsupervised learning discovers patterns in unlabeled data",
                    "B": "Supervised learning works with smaller datasets while unsupervised learning requires big data",
                    "C": "Supervised learning is faster than unsupervised learning in all scenarios",
                    "D": "Supervised learning only works with numerical data while unsupervised learning handles text"
                },
                "correct_answer": "A"
            },
            {
                "question": "Which database normalization form eliminates transitive dependencies?",
                "options": {"A": "Third Normal Form (3NF)", "B": "Second Normal Form (2NF)", "C": "Boyce-Codd Normal Form (BCNF)", "D": "Fourth Normal Form (4NF)"},
                "correct_answer": "A"
            },
            {
                "question": "What is the time complexity of quicksort in the average case?",
                "options": {"A": "O(n log n)", "B": "O(n²)", "C": "O(n)", "D": "O(log n)"},
                "correct_answer": "A"
            },
            {
                "question": "Which network protocol operates at the Transport layer of the OSI model?",
                "options": {"A": "TCP", "B": "Ethernet", "C": "HTTP", "D": "ARP"},
                "correct_answer": "A"
            },
            {
                "question": "What principle ensures a class should have only one reason to change?",
                "options": {
                    "A": "Single Responsibility Principle",
                    "B": "Open/Closed Principle",
                    "C": "Liskov Substitution Principle",
                    "D": "Interface Segregation Principle"
                },
                "correct_answer": "A"
            },
            {
                "question": "What does REST stand for in web API design?",
                "options": {
                    "A": "Representational State Transfer",
                    "B": "Remote Execution and Service Technology",
                    "C": "Resource Encoded State Transmission",
                    "D": "Relational Entity Service Template"
                },
                "correct_answer": "A"
            },
            {
                "question": "Which data structure uses LIFO (Last In, First Out) ordering?",
                "options": {"A": "Queue", "B": "Stack", "C": "Linked List", "D": "Heap"},
                "correct_answer": "B"
            },
            {
                "question": "What is the purpose of a foreign key in a relational database?",
                "options": {
                    "A": "To encrypt sensitive data in the table",
                    "B": "To uniquely identify each row in a table",
                    "C": "To establish a link between two tables",
                    "D": "To index the table for faster queries"
                },
                "correct_answer": "C"
            },
            {
                "question": "Which HTTP status code indicates a successful response?",
                "options": {"A": "404", "B": "500", "C": "301", "D": "200"},
                "correct_answer": "D"
            },
            {
                "question": "What is the main advantage of using a hash table?",
                "options": {
                    "A": "Guaranteed sorted order of elements",
                    "B": "O(1) average-case lookup time",
                    "C": "Minimal memory usage",
                    "D": "Supports duplicate keys natively"
                },
                "correct_answer": "B"
            },
        ]
        return self._randomize_questions(questions[:num_questions])

    def _generate_mathematics_questions(self, num_questions: int) -> List[Dict]:
        questions = [
            {
                "question": "What is the fundamental theorem of calculus primarily concerned with?",
                "options": {
                    "A": "The relationship between differentiation and integration",
                    "B": "The convergence of infinite series",
                    "C": "The properties of prime numbers",
                    "D": "The geometry of curved surfaces"
                },
                "correct_answer": "A"
            },
            {
                "question": "In probability theory, what does Bayes' theorem calculate?",
                "options": {
                    "A": "Conditional probability based on prior knowledge",
                    "B": "Expected value of random variables",
                    "C": "Standard deviation of a distribution",
                    "D": "Correlation coefficient between variables"
                },
                "correct_answer": "A"
            },
            {
                "question": "What is the Pythagorean theorem used to calculate?",
                "options": {
                    "A": "The relationship between sides of a right triangle",
                    "B": "The area of a circle",
                    "C": "The volume of a sphere",
                    "D": "The surface area of a cylinder"
                },
                "correct_answer": "A"
            },
            {
                "question": "Which mathematical concept describes the instantaneous rate of change?",
                "options": {"A": "Integral", "B": "Limit", "C": "Derivative", "D": "Matrix"},
                "correct_answer": "C"
            },
            {
                "question": "What is the central limit theorem fundamental to?",
                "options": {
                    "A": "Statistical inference and hypothesis testing",
                    "B": "Linear algebra transformations",
                    "C": "Number theory prime distribution",
                    "D": "Geometric proofs and constructions"
                },
                "correct_answer": "A"
            },
            {
                "question": "What does the determinant of a matrix indicate?",
                "options": {
                    "A": "The rank of the matrix",
                    "B": "Whether the matrix is invertible",
                    "C": "The number of eigenvalues",
                    "D": "The trace of the matrix"
                },
                "correct_answer": "B"
            },
            {
                "question": "What is Euler's formula e^(iπ) + 1 = 0 an example of?",
                "options": {
                    "A": "A connection between five fundamental mathematical constants",
                    "B": "A proof of the Pythagorean theorem",
                    "C": "The definition of a complex number",
                    "D": "A formula for computing π"
                },
                "correct_answer": "A"
            },
            {
                "question": "In set theory, what does A ∩ B represent?",
                "options": {
                    "A": "Elements in A or B but not both",
                    "B": "Elements in A but not in B",
                    "C": "Elements common to both A and B",
                    "D": "All elements in A and B combined"
                },
                "correct_answer": "C"
            },
            {
                "question": "What type of function satisfies f(-x) = -f(x)?",
                "options": {"A": "Even function", "B": "Odd function", "C": "Periodic function", "D": "Bijective function"},
                "correct_answer": "B"
            },
            {
                "question": "What is the sum of interior angles of a triangle?",
                "options": {"A": "90°", "B": "270°", "C": "360°", "D": "180°"},
                "correct_answer": "D"
            },
        ]
        return self._randomize_questions(questions[:num_questions])

    def _generate_history_questions(self, num_questions: int) -> List[Dict]:
        questions = [
            {
                "question": "What was the primary impact of the Industrial Revolution on society?",
                "options": {
                    "A": "Shift from agricultural to industrial society",
                    "B": "Expansion of empires",
                    "C": "Development of democracy",
                    "D": "Advancement in arts and culture"
                },
                "correct_answer": "A"
            },
            {
                "question": "Which period is characterized by the revival of classical learning and wisdom?",
                "options": {"A": "Medieval Period", "B": "Renaissance", "C": "Enlightenment", "D": "Romantic Era"},
                "correct_answer": "B"
            },
            {
                "question": "What was a main cause of World War I?",
                "options": {
                    "A": "Economic competition alone",
                    "B": "Nationalism and entangled alliance systems",
                    "C": "Religious conflicts between nations",
                    "D": "A dispute over colonial Africa"
                },
                "correct_answer": "B"
            },
            {
                "question": "The French Revolution was primarily driven by which underlying cause?",
                "options": {
                    "A": "Foreign invasion of France",
                    "B": "Social inequality and Enlightenment ideas",
                    "C": "A succession crisis for the throne",
                    "D": "Economic prosperity and expansion"
                },
                "correct_answer": "B"
            },
            {
                "question": "What was the significance of the Magna Carta (1215)?",
                "options": {
                    "A": "It established universal suffrage in England",
                    "B": "It limited the powers of the English monarch under law",
                    "C": "It created the British Parliament",
                    "D": "It ended the Hundred Years' War"
                },
                "correct_answer": "B"
            },
            {
                "question": "Which event is considered the immediate trigger of World War I?",
                "options": {
                    "A": "The sinking of the Lusitania",
                    "B": "The invasion of Poland",
                    "C": "The assassination of Archduke Franz Ferdinand",
                    "D": "The fall of the Ottoman Empire"
                },
                "correct_answer": "C"
            },
            {
                "question": "What characterized the Cold War between the USA and USSR?",
                "options": {
                    "A": "Direct large-scale military conflict",
                    "B": "Political tension, arms race, and proxy wars",
                    "C": "Economic cooperation and trade agreements",
                    "D": "Joint space exploration programs"
                },
                "correct_answer": "B"
            },
            {
                "question": "Which ancient civilization built the Colosseum?",
                "options": {"A": "Greek", "B": "Egyptian", "C": "Roman", "D": "Persian"},
                "correct_answer": "C"
            },
            {
                "question": "What was the main purpose of the Silk Road?",
                "options": {
                    "A": "Military conquest between empires",
                    "B": "Trade and cultural exchange between East and West",
                    "C": "Religious pilgrimage routes",
                    "D": "Transportation of slaves"
                },
                "correct_answer": "B"
            },
            {
                "question": "The American Declaration of Independence was signed in which year?",
                "options": {"A": "1765", "B": "1783", "C": "1776", "D": "1789"},
                "correct_answer": "C"
            },
        ]
        return self._randomize_questions(questions[:num_questions])

    def _generate_chemistry_questions(self, num_questions: int) -> List[Dict]:
        questions = [
            {
                "question": "What determines the polarity of a covalent bond?",
                "options": {
                    "A": "The number of shared electron pairs",
                    "B": "The mass of the bonded atoms",
                    "C": "The difference in electronegativity between atoms",
                    "D": "The distance between atomic nuclei"
                },
                "correct_answer": "C"
            },
            {
                "question": "According to Le Chatelier's principle, how does a system at equilibrium respond to stress?",
                "options": {
                    "A": "It shifts to counteract the applied stress",
                    "B": "It increases the reaction rate in both directions",
                    "C": "It maintains the equilibrium position unchanged",
                    "D": "It spontaneously breaks down into products"
                },
                "correct_answer": "A"
            },
            {
                "question": "Which type of chemical reaction involves the exchange of ions between compounds?",
                "options": {
                    "A": "Double displacement reaction",
                    "B": "Synthesis reaction",
                    "C": "Decomposition reaction",
                    "D": "Single displacement reaction"
                },
                "correct_answer": "A"
            },
            {
                "question": "What is the primary quantum number that determines an electron's energy level?",
                "options": {
                    "A": "Principal quantum number (n)",
                    "B": "Azimuthal quantum number (l)",
                    "C": "Magnetic quantum number (ml)",
                    "D": "Spin quantum number (ms)"
                },
                "correct_answer": "A"
            },
            {
                "question": "What property of gases is described by Boyle's Law?",
                "options": {
                    "A": "The inverse relationship between pressure and volume",
                    "B": "The direct relationship between temperature and volume",
                    "C": "The relationship between moles and volume",
                    "D": "The effect of temperature on pressure"
                },
                "correct_answer": "A"
            },
            {
                "question": "What is the pH of a neutral solution at 25°C?",
                "options": {"A": "0", "B": "7", "C": "14", "D": "1"},
                "correct_answer": "B"
            },
            {
                "question": "Which subatomic particle determines the atomic number of an element?",
                "options": {"A": "Neutron", "B": "Electron", "C": "Proton", "D": "Positron"},
                "correct_answer": "C"
            },
            {
                "question": "What type of bond involves the sharing of electron pairs between atoms?",
                "options": {"A": "Ionic bond", "B": "Hydrogen bond", "C": "Metallic bond", "D": "Covalent bond"},
                "correct_answer": "D"
            },
            {
                "question": "What is Avogadro's number approximately equal to?",
                "options": {"A": "6.022 × 10²³", "B": "3.14 × 10¹⁰", "C": "9.81 × 10¹²", "D": "1.67 × 10⁻²⁷"},
                "correct_answer": "A"
            },
            {
                "question": "Which gas law relates the pressure and temperature of a fixed volume of gas?",
                "options": {"A": "Boyle's Law", "B": "Charles's Law", "C": "Gay-Lussac's Law", "D": "Dalton's Law"},
                "correct_answer": "C"
            },
        ]
        return self._randomize_questions(questions[:num_questions])

    def _generate_general_questions(self, num_questions: int) -> List[Dict]:
        """Generate content-aware questions, falling back to generic ones"""
        questions: List[Dict] = []

        if self._last_text_analyzed:
            key_concepts = self._extract_key_concepts(self._last_text_analyzed)
            for concept in key_concepts[:num_questions]:
                questions.append({
                    "question": f"What is the significance of {concept} in the context of the material?",
                    "options": {
                        "A": "It represents a minor detail with limited importance",
                        "B": "It plays a crucial role in understanding the subject matter",
                        "C": "It is mentioned only as background information",
                        "D": "It is unrelated to the main topic"
                    },
                    "correct_answer": "B"
                })

        # Top-up with generic questions if needed
        generic_pool = [
            {
                "question": "What is the most effective approach when studying a complex subject?",
                "options": {
                    "A": "Memorizing all details without understanding context",
                    "B": "Building understanding through systematic study of core concepts",
                    "C": "Focusing only on the final conclusions",
                    "D": "Skipping foundational material to save time"
                },
                "correct_answer": "B"
            },
            {
                "question": "Which of the following best describes a key principle discussed in the material?",
                "options": {
                    "A": "Systematic approaches yield optimal results through structured methodology",
                    "B": "Random processes produce consistent outcomes regardless of conditions",
                    "C": "Isolated factors determine overall system performance independently",
                    "D": "Simplified models capture all essential aspects of complex phenomena"
                },
                "correct_answer": "A"
            },
            {
                "question": "What role does evidence play in forming conclusions within this subject area?",
                "options": {
                    "A": "Evidence is irrelevant; conclusions rely on intuition",
                    "B": "Evidence is used selectively to support predetermined conclusions",
                    "C": "Evidence forms the foundation for drawing valid and reliable conclusions",
                    "D": "Conclusions are formed first and evidence is gathered later"
                },
                "correct_answer": "C"
            },
        ]

        while len(questions) < num_questions:
            questions.extend(generic_pool)

        return self._randomize_questions(questions[:num_questions])

    # -------------------------------------------------------------------------
    # PUBLIC: Summary generation
    # -------------------------------------------------------------------------

    def generate_summary(self, text: str, mode: str = "bullet") -> str:
        """Generate summary using Ollama with rule-based fallback"""
        if not self.providers:
            raise Exception("Ollama is not available. Please ensure Ollama is running.")

        for provider in self.providers:
            try:
                if provider['name'] == 'ollama':
                    summary = self._generate_ollama_summary(provider, text, mode)
                    if self._is_valid_summary(summary):
                        return summary
                    else:
                        logging.warning("AI generated instructions instead of summary, using rule-based fallback")
                        return self._generate_rule_based_summary(text)
            except Exception as e:
                logging.error(f"Ollama summary generation failed: {e}")
                return self._generate_rule_based_summary(text)

        return self._generate_rule_based_summary(text)

    def _is_valid_summary(self, summary: str) -> bool:
        """Check if the generated content is a valid summary or instructions"""
        summary_lower = summary.lower()
        instruction_indicators = [
            'how to create', 'section 1:', 'step 1:', 'your task is',
            'you need to', 'consider a', 'question:', 'answer:',
            'imagine you', 'suppose you', 'first, you', 'next,', 'finally,'
        ]
        for indicator in instruction_indicators:
            if indicator in summary_lower:
                return False
        has_topic = 'topic:' in summary_lower
        has_bullets = '•' in summary
        return has_topic and has_bullets

    def _generate_rule_based_summary(self, text: str) -> str:
        """Generate summary using rule-based approach"""
        try:
            from rule_based_summarizer import rule_based_summarizer
            return rule_based_summarizer.create_summary(text)
        except Exception as e:
            logging.error(f"Rule-based summarizer failed: {e}")
            return self._generate_simple_summary(text)

    def _generate_simple_summary(self, text: str) -> str:
        """Generate a minimal plain-text summary as last-resort fallback"""
        sentences = [s.strip() for s in text.split('.') if len(s.strip()) > 20]
        summary_parts = ["Topic: General Summary\n"]
        for sentence in sentences[:5]:
            summary_parts.append(f"• {sentence}")
        return "\n".join(summary_parts)

    def _generate_ollama_summary(self, provider: Dict, text: str, mode: str) -> str:
        """Generate summary using Ollama"""
        prompt = self._get_summary_prompt(text, mode)
        response = provider['client'].chat(provider['model'], [
            {"role": "system", "content": "You are an expert summarizer. Create summaries with topic-specific headings. Always use the format exactly as specified in the prompt."},
            {"role": "user", "content": prompt}
        ])
        if response:
            return response.strip()
        raise Exception("No response from Ollama")

    def _get_summary_prompt(self, text: str, mode: str) -> str:
        """Build the summary prompt, respecting the requested mode"""
        truncated_text = text[:3000]

        if mode == "paragraph":
            style_instruction = "Write each section as a short paragraph instead of bullet points."
        else:
            style_instruction = "Use bullet points (•) for each point under every section."

        return f"""TEXT: {truncated_text}

TASK: Create a structured summary using EXACTLY this format. {style_instruction}

Topic: [main topic from text]

[Section Title]
• point from text
• point from text
• point from text
• point from text
• point from text

[Another Section Title]
• point from text
• point from text
• point from text
• point from text
• point from text

[Third Section Title]
• point from text
• point from text
• point from text
• point from text
• point from text

Start with Topic:"""

    # -------------------------------------------------------------------------
    # PUBLIC: Chat
    # -------------------------------------------------------------------------

    def chat_with_ai(self, message: str, provider: str = 'ollama') -> str:
        """Chat with AI using available provider"""
        if not self.providers:
            raise Exception("Ollama is not available. Please ensure Ollama is running.")

        for p in self.providers:
            if p['name'] == provider:
                try:
                    response = p['client'].chat(p['model'], [
                        {"role": "system", "content": "You are a helpful AI assistant. Give brief, clear answers."},
                        {"role": "user", "content": message}
                    ])
                    return response.strip()
                except Exception as e:
                    logging.error(f"Chat with {provider} failed: {e}")
                    raise Exception(f"Chat with {provider} failed: {e}")

        raise Exception(f"Provider {provider} not available")

    # -------------------------------------------------------------------------
    # Text analysis helpers
    # -------------------------------------------------------------------------

    def _extract_topic_from_text(self, text: str) -> str:
        """Extract main topic from text for Wikipedia search"""
        words = text.split()
        topic_words = [w for w in words if w.istitle() and len(w) > 3]
        if not topic_words:
            topic_words = [w for w in words if len(w) > 6 and w.isalpha()]
        return ' '.join(topic_words[:3]) if topic_words else 'science'

    def _extract_main_topic(self, text: str) -> str:
        """Extract the main topic from text"""
        topic_patterns = [
            r'focuses? on ([^.]+)', r'about ([^.]+)', r'regarding ([^.]+)',
            r'concerns? ([^.]+)', r'covers? ([^.]+)', r'discusses? ([^.]+)',
        ]
        for pattern in topic_patterns:
            match = re.search(pattern, text.lower())
            if match:
                return match.group(1).strip()

        words = re.findall(r'\b[a-zA-Z]{5,}\b', text.lower())
        stop = {'this', 'that', 'with', 'from', 'they', 'have', 'been', 'will', 'would', 'could', 'should'}
        meaningful = [w for w in words if w not in stop]
        if meaningful:
            return Counter(meaningful).most_common(1)[0][0].title()
        return "Subject Matter"

    def _extract_key_concepts(self, text: str) -> List[str]:
        """Extract key concepts from text"""
        concept_patterns = [
            r'([^.]+) (?:is|are|refers to|means?|represents?|defines?|describes?)',
            r'important ([^.]+)', r'key ([^.]+)', r'main ([^.]+)',
            r'primary ([^.]+)', r'essential ([^.]+)', r'fundamental ([^.]+)'
        ]
        concepts: List[str] = []
        for pattern in concept_patterns:
            for match in re.findall(pattern, text.lower()):
                concept = match if isinstance(match, str) else match[0]
                if concept not in concepts:
                    concepts.append(concept.title())

        capitalized_terms = re.findall(r'\b[A-Z][a-z]+(?:[A-Z][a-z]+)?\b', text)
        for term in capitalized_terms:
            if len(term) > 4 and term not in concepts:
                concepts.append(term)

        return concepts[:8]

    # -------------------------------------------------------------------------
    # HTML summary formatting helpers
    # -------------------------------------------------------------------------

    def _get_dynamic_summary_sections(self, text: str) -> List[Tuple[str, List[str]]]:
        """Generate dynamic sections based on actual content analysis"""
        text_lower = text.lower()
        is_technical  = any(w in text_lower for w in ['system', 'process', 'method', 'algorithm', 'function', 'data', 'analysis'])
        is_theoretical = any(w in text_lower for w in ['theory', 'concept', 'principle', 'framework', 'model', 'hypothesis'])
        is_practical   = any(w in text_lower for w in ['application', 'practice', 'implementation', 'example', 'case', 'real-world'])
        is_research    = any(w in text_lower for w in ['research', 'study', 'investigation', 'experiment', 'analysis', 'finding'])

        sections: List[Tuple[str, List[str]]] = []

        main_topic = self._extract_main_topic(text)
        sections.append((
            "MAIN TOPIC:",
            [f"The content focuses on {main_topic}, providing comprehensive coverage with detailed explanations and relevant examples."]
        ))

        key_concepts = self._extract_key_concepts(text)
        if key_concepts:
            sections.append(("KEY CONCEPTS:", key_concepts))

        if is_theoretical:
            principles = self._extract_generic_items(
                text, [r'principle of ([^.]+)', r'([^.]+) principle', r'based on ([^.]+) principle'],
                limit=6
            )
            if principles:
                sections.append(("CORE PRINCIPLES:", principles))

        if is_practical:
            applications = self._extract_generic_items(
                text, [r'applied to ([^.]+)', r'application in ([^.]+)', r'used for ([^.]+)', r'real-world ([^.]+)'],
                limit=6
            )
            if applications:
                sections.append(("PRACTICAL APPLICATIONS:", applications))

        if is_technical:
            details = self._extract_generic_items(
                text, [r'technical ([^.]+)', r'algorithm ([^.]+)', r'method ([^.]+)', r'process ([^.]+)'],
                limit=6
            )
            if details:
                sections.append(("TECHNICAL DETAILS:", details))

        if is_research:
            findings = self._extract_generic_items(
                text, [r'finding ([^.]+)', r'result ([^.]+)', r'conclusion ([^.]+)', r'evidence ([^.]+)'],
                limit=6
            )
            if findings:
                sections.append(("RESEARCH FINDINGS:", findings))

        # Ensure at least 3 sections
        if len(sections) < 3:
            sections.append((
                "SUMMARY:",
                [s.strip() for s in text.split('.') if len(s.strip()) > 20][:6]
            ))

        return sections  # FIX: was missing return statement

    def _extract_generic_items(self, text: str, patterns: List[str], limit: int = 6) -> List[str]:
        """Generic helper to extract items matching any of the given regex patterns"""
        items: List[str] = []
        for pattern in patterns:
            for match in re.findall(pattern, text.lower()):
                item = match if isinstance(match, str) else match[0]
                if item not in items:
                    items.append(item.title())
        return items[:limit]

    def _format_summary_html_from_sections(self, sections: List[Tuple[str, List[str]]]) -> str:
        """Format summary sections as HTML with dark theme styling"""
        colors = [
            "linear-gradient(135deg, #6366f1 0%, #8b5cf6 100%)",
            "linear-gradient(135deg, #8b5cf6 0%, #d946ef 100%)",
            "linear-gradient(135deg, #d946ef 0%, #ec4899 100%)",
            "linear-gradient(135deg, #ec4899 0%, #f43f5e 100%)",
            "linear-gradient(135deg, #f43f5e 0%, #ef4444 100%)",
            "linear-gradient(135deg, #ef4444 0%, #f97316 100%)"
        ]
        solid_colors = ["#6366f1", "#8b5cf6", "#d946ef", "#ec4899", "#f43f5e", "#ef4444"]

        html_parts = ['<div style="font-family: \'Segoe UI\', Tahoma, Geneva, Verdana, sans-serif; line-height: 1.6; max-width: 800px; margin: 0 auto; padding: 20px;">']

        for i, (heading, points) in enumerate(sections):
            gradient = colors[i % len(colors)]
            border_color = solid_colors[i % len(solid_colors)]

            html_parts.append(f'''
            <div style="margin: 25px 0 15px 0; padding: 12px; background: {gradient}; color: white; border-radius: 8px; font-weight: bold; font-size: 18px; text-shadow: 1px 1px 2px rgba(0,0,0,0.3);">
                {heading}
            </div>
            ''')

            for point in points:
                html_parts.append(f'''
                <div style="margin: 8px 0 8px 25px; padding: 10px 15px; background: #2d3748; border-left: 4px solid {border_color}; border-radius: 0 4px 4px 0; color: #e2e8f0; font-size: 14px;">
                    {point}
                </div>
                ''')

        html_parts.append('</div>')
        return ''.join(html_parts)


# Create global instance
enhanced_ai_service = EnhancedAIService()