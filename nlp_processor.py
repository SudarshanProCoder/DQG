import csv
import re
from typing import List, Dict
import random
import pandas as pd

try:
    import pdfplumber
except Exception:
    pdfplumber = None


class NLPProcessor:
    """Process CSV/PDF files and extract questions using basic NLP techniques"""

    @staticmethod
    def process_csv(file_path: str) -> List[Dict]:
        """
        Process CSV file containing questions
        Expected columns: Question, Option A, Option B, Option C, Option D, Answer, BL Level
        Optional columns: Topic, Difficulty
        """
        questions: List[Dict] = []
        try:
            df = pd.read_csv(file_path)
            for _, row in df.iterrows():
                question_text = str(row.get('Question', '')).strip()
                if not question_text:
                    continue
                questions.append({
                    'question_text': question_text,
                    'option_a': str(row.get('Option A', '')).strip(),
                    'option_b': str(row.get('Option B', '')).strip(),
                    'option_c': str(row.get('Option C', '')).strip(),
                    'option_d': str(row.get('Option D', '')).strip(),
                    'correct_answer': str(row.get('Answer', 'A')).strip().upper()[:1] or 'A',
                    'bl_level': str(row.get('BL Level', NLPProcessor.extract_bl_level_from_text(question_text))).strip(),
                    'topic': str(row.get('Topic', NLPProcessor.extract_topic_from_question(question_text))).strip(),
                    'difficulty': str(row.get('Difficulty', NLPProcessor.assign_difficulty(question_text))).strip()
                })
        except Exception:
            # Fallback plain csv reader
            with open(file_path, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    question_text = row.get('Question', '').strip()
                    if not question_text:
                        continue
                    questions.append({
                        'question_text': question_text,
                        'option_a': row.get('Option A', '').strip(),
                        'option_b': row.get('Option B', '').strip(),
                        'option_c': row.get('Option C', '').strip(),
                        'option_d': row.get('Option D', '').strip(),
                        'correct_answer': (row.get('Answer', 'A').strip().upper()[:1] or 'A'),
                        'bl_level': row.get('BL Level', NLPProcessor.extract_bl_level_from_text(question_text)).strip(),
                        'topic': row.get('Topic', NLPProcessor.extract_topic_from_question(question_text)).strip(),
                        'difficulty': row.get('Difficulty', NLPProcessor.assign_difficulty(question_text)).strip()
                    })
        return questions

    @staticmethod
    def process_pdf(file_path: str) -> List[Dict]:
        """Parse a PDF and heuristically generate MCQs from sentences.
        Heuristic: Extract lines ending with '?', generate distractors using noun/keyword variations.
        """
        if not pdfplumber:
            return []

        text_lines: List[str] = []
        try:
            with pdfplumber.open(file_path) as pdf:
                for page in pdf.pages:
                    page_text = page.extract_text() or ''
                    for line in page_text.split('\n'):
                        cleaned = line.strip()
                        if cleaned:
                            text_lines.append(cleaned)
        except Exception:
            return []

        questions: List[Dict] = []
        for line in text_lines:
            # Pick lines that look like questions
            if '?' in line or re.search(r"^(What|Which|When|Where|Why|How)\b", line, re.I):
                q = line
                options = NLPProcessor._generate_options_from_text(q)
                questions.append({
                    'question_text': q if q.endswith('?') else (q + '?'),
                    'option_a': options[0],
                    'option_b': options[1],
                    'option_c': options[2],
                    'option_d': options[3],
                    'correct_answer': 'A',  # heuristic: first generated option
                    'bl_level': NLPProcessor.extract_bl_level_from_text(q),
                    'topic': NLPProcessor.extract_topic_from_question(q),
                    'difficulty': NLPProcessor.assign_difficulty(q)
                })
        return questions

    @staticmethod
    def _generate_options_from_text(text: str) -> List[str]:
        """Very simple distractor generation using keyword perturbations."""
        base = re.sub(r"\s+", ' ', text).strip(' ?.')
        # Extract a keyword (last noun-like word)
        tokens = re.findall(r"[A-Za-z][A-Za-z0-9_-]+", base)
        keyword = tokens[-1] if tokens else 'Answer'
        variants = list({
            f"{keyword}",
            f"Not {keyword}",
            f"{keyword} (alternative)",
            f"None of the above"
        })
        while len(variants) < 4:
            variants.append(f"Option {len(variants)+1}")
        random.shuffle(variants)
        # Ensure first becomes the correct one by swapping
        correct = f"{keyword}"
        if correct in variants:
            idx = variants.index(correct)
            variants[0], variants[idx] = variants[idx], variants[0]
        else:
            variants[0] = correct
        return variants[:4]

    @staticmethod
    def extract_topic_from_question(question_text: str) -> str:
        topic_keywords = {
            'Data Structures': ['array', 'linked list', 'stack', 'queue', 'tree', 'graph', 'heap'],
            'Algorithms': ['sort', 'search', 'algorithm', 'complexity', 'recursion'],
            'Machine Learning': ['learning', 'neural', 'classifier', 'model', 'training', 'gradient'],
            'Python': ['python', 'syntax', 'loop', 'function', 'class'],
            'Database': ['database', 'sql', 'query', 'table', 'index'],
            'Web Development': ['html', 'css', 'javascript', 'http', 'web']
        }
        ql = question_text.lower()
        for topic, kws in topic_keywords.items():
            if any(k in ql for k in kws):
                return topic
        return 'General'

    @staticmethod
    def extract_bl_level_from_text(text: str) -> str:
        tl = text.lower()
        if any(w in tl for w in ['what is', 'which', 'define', 'list']):
            return 'Remember'
        if any(w in tl for w in ['how', 'why', 'explain', 'understand']):
            return 'Understand'
        if any(w in tl for w in ['solve', 'implement', 'use', 'apply']):
            return 'Apply'
        if any(w in tl for w in ['analyze', 'compare', 'differentiate']):
            return 'Analyze'
        if any(w in tl for w in ['evaluate', 'assess', 'judge']):
            return 'Evaluate'
        if any(w in tl for w in ['create', 'design', 'develop', 'construct']):
            return 'Create'
        return 'Remember'

    @staticmethod
    def assign_difficulty(question_text: str) -> str:
        ql = question_text.lower()
        if any(k in ql for k in ['optimize', 'design', 'prove', 'complex', 'dynamic']):
            return 'Hard'
        if len(question_text) > 200:
            return 'Medium'
        return 'Easy'

    @staticmethod
    def generate_random_question_set(questions: List[Dict], num_questions: int,
                                     bl_level_filter: str = None,
                                     difficulty_filter: str = None,
                                     topic_filter: str = None) -> List[Dict]:
        filtered = questions
        if bl_level_filter and bl_level_filter != 'All':
            filtered = [q for q in filtered if q.get('bl_level', '').lower() == bl_level_filter.lower()]
        if difficulty_filter and difficulty_filter != 'All':
            filtered = [q for q in filtered if q.get('difficulty', '').lower() == difficulty_filter.lower()]
        if topic_filter and topic_filter != 'All':
            filtered = [q for q in filtered if q.get('topic', '').lower() == topic_filter.lower()]
        if not filtered:
            return []
        k = min(num_questions, len(filtered))
        return random.sample(filtered, k)

import csv
import re
import os
import pandas as pd
from typing import List, Dict
import random

class NLPProcessor:
    """Process CSV/PDF files and extract questions using NLP techniques"""
    
    @staticmethod
    def process_csv(file_path: str) -> List[Dict]:
        """
        Process CSV file containing questions
        Expected format: Question, Option A, Option B, Option C, Option D, Answer, BL Level
        """
        questions = []
        
        try:
            df = pd.read_csv(file_path)
            
            for index, row in df.iterrows():
                if pd.isna(row.get('Question')) or row.get('Question').strip() == '':
                    continue
                    
                question_data = {
                    'question_text': str(row['Question']).strip(),
                    'option_a': str(row.get('Option A', '')).strip(),
                    'option_b': str(row.get('Option B', '')).strip(),
                    'option_c': str(row.get('Option C', '')).strip(),
                    'option_d': str(row.get('Option D', '')).strip(),
                    'correct_answer': str(row.get('Answer', 'A')).strip().upper(),
                    'bl_level': str(row.get('BL Level', 'Remember')).strip(),
                    'topic': str(row.get('Topic', 'General')).strip(),
                    'difficulty': str(row.get('Difficulty', 'Medium')).strip()
                }
                questions.append(question_data)
                
        except Exception as e:
            print(f"Error processing CSV: {e}")
            # Fallback: Try basic CSV reading
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    reader = csv.DictReader(f)
                    for row in reader:
                        if row.get('Question') and row['Question'].strip():
                            question_data = {
                                'question_text': row['Question'].strip(),
                                'option_a': row.get('Option A', '').strip(),
                                'option_b': row.get('Option B', '').strip(),
                                'option_c': row.get('Option C', '').strip(),
                                'option_d': row.get('Option D', '').strip(),
                                'correct_answer': row.get('Answer', 'A').strip().upper(),
                                'bl_level': row.get('BL Level', 'Remember').strip(),
                                'topic': row.get('Topic', 'General').strip(),
                                'difficulty': row.get('Difficulty', 'Medium').strip()
                            }
                            questions.append(question_data)
            except Exception as e2:
                print(f"Error in fallback CSV processing: {e2}")
                
        return questions
    
    @staticmethod
    def extract_topic_from_question(question_text: str) -> str:
        """Extract topic from question text using keyword matching"""
        topic_keywords = {
            'Data Structures': ['array', 'linked list', 'stack', 'queue', 'tree', 'graph', 'heap'],
            'Algorithms': ['sort', 'search', 'algorithm', 'complexity', 'recursion'],
            'Machine Learning': ['learning', 'neural', 'classifier', 'model', 'training'],
            'Python': ['python', 'syntax', 'loop', 'function', 'class'],
            'Database': ['database', 'sql', 'query', 'table', 'database'],
            'Web Development': ['html', 'css', 'javascript', 'http', 'web']
        }
        
        question_lower = question_text.lower()
        
        for topic, keywords in topic_keywords.items():
            if any(keyword in question_lower for keyword in keywords):
                return topic
        
        return 'General'
    
    @staticmethod
    def extract_bl_level_from_text(text: str) -> str:
        """Extract Bloom's taxonomy level from text"""
        text_lower = text.lower()
        
        if any(word in text_lower for word in ['what is', 'which', 'define', 'list']):
            return 'Remember'
        elif any(word in text_lower for word in ['how', 'why', 'explain', 'understand']):
            return 'Understand'
        elif any(word in text_lower for word in ['solve', 'implement', 'use', 'apply']):
            return 'Apply'
        elif any(word in text_lower for word in ['analyze', 'compare', 'differentiate']):
            return 'Analyze'
        elif any(word in text_lower for word in ['create', 'design', 'develop', 'construct']):
            return 'Create'
        elif any(word in text_lower for word in ['evaluate', 'assess', 'judge']):
            return 'Evaluate'
        
        return 'Remember'
    
    @staticmethod
    def assign_difficulty(question_text: str) -> str:
        """Assign difficulty based on question characteristics"""
        complexity_indicators = [
            'complexity', 'algorithm', 'implement', 'analyze', 'optimize',
            'design', 'complex', 'advanced', 'recursive', 'dynamic'
        ]
        
        question_lower = question_text.lower()
        
        if any(indicator in question_lower for indicator in complexity_indicators):
            return 'Hard'
        elif len(question_text) > 200:
            return 'Medium'
        else:
            return 'Easy'
    
    @staticmethod
    def generate_random_question_set(questions: List[Dict], num_questions: int, 
                                     bl_level_filter: str = None, 
                                     difficulty_filter: str = None,
                                     topic_filter: str = None) -> List[Dict]:
        """Generate a random set of questions based on filters"""
        filtered = questions
        
        if bl_level_filter and bl_level_filter != 'All':
            filtered = [q for q in filtered if q['bl_level'].lower() == bl_level_filter.lower()]
        
        if difficulty_filter and difficulty_filter != 'All':
            filtered = [q for q in filtered if q['difficulty'].lower() == difficulty_filter.lower()]
        
        if topic_filter and topic_filter != 'All':
            filtered = [q for q in filtered if q['topic'].lower() == topic_filter.lower()]
        
        # Randomly select questions
        num_questions = min(num_questions, len(filtered))
        return random.sample(filtered, num_questions) if filtered else []

