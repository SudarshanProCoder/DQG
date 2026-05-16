import csv
import re
from typing import List, Dict, Set, Optional
import random
import pandas as pd

try:
    import pdfplumber
except Exception:
    pdfplumber = None

# Advanced NLP libraries - try spaCy first, fallback to NLTK
try:
    import spacy
    SPACY_AVAILABLE = True
    try:
        # Try to load English model
        nlp_spacy = spacy.load("en_core_web_sm")
    except OSError:
        # Model not installed, will try to load lazily
        nlp_spacy = None
        SPACY_AVAILABLE = False
except ImportError:
    SPACY_AVAILABLE = False
    nlp_spacy = None

try:
    import nltk
    from nltk.tokenize import word_tokenize, sent_tokenize
    from nltk.stem import WordNetLemmatizer
    from nltk.tag import pos_tag
    from nltk.chunk import ne_chunk
    NLTK_AVAILABLE = True
    try:
        # Download required NLTK data
        nltk.download('punkt', quiet=True)
        nltk.download('wordnet', quiet=True)
        nltk.download('averaged_perceptron_tagger', quiet=True)
        nltk.download('maxent_ne_chunker', quiet=True)
        nltk.download('words', quiet=True)
        lemmatizer = WordNetLemmatizer()
    except Exception:
        NLTK_AVAILABLE = False
        lemmatizer = None
except ImportError:
    NLTK_AVAILABLE = False
    lemmatizer = None

# TF-IDF for keyword extraction (optional)
try:
    from sklearn.feature_extraction.text import TfidfVectorizer
    SKLEARN_AVAILABLE = True
except ImportError:
    SKLEARN_AVAILABLE = False


class NLPProcessor:
    """Process CSV/PDF files and extract questions using advanced NLP techniques"""

    @staticmethod
    def _load_spacy_model():
        """Lazy load spaCy model"""
        global nlp_spacy, SPACY_AVAILABLE
        if not SPACY_AVAILABLE:
            return None
        if nlp_spacy is None:
            try:
                nlp_spacy = spacy.load("en_core_web_sm")
            except OSError:
                SPACY_AVAILABLE = False
                return None
        return nlp_spacy

    @staticmethod
    def tokenize(text: str) -> List[str]:
        """Tokenize text using spaCy or NLTK"""
        if not text:
            return []
        
        # Try spaCy first
        nlp = NLPProcessor._load_spacy_model()
        if nlp:
            doc = nlp(text)
            return [token.text for token in doc]
        
        # Fallback to NLTK
        if NLTK_AVAILABLE:
            try:
                return word_tokenize(text)
            except Exception:
                pass
        
        # Final fallback: simple regex
        return re.findall(r'\b\w+\b', text.lower())

    @staticmethod
    def lemmatize(text: str) -> List[str]:
        """Lemmatize text to extract base forms of words"""
        if not text:
            return []
        
        # Try spaCy first
        nlp = NLPProcessor._load_spacy_model()
        if nlp:
            doc = nlp(text)
            lemmas = [token.lemma_.lower() for token in doc if not token.is_stop and not token.is_punct]
            return lemmas
        
        # Fallback to NLTK
        if NLTK_AVAILABLE and lemmatizer:
            try:
                tokens = word_tokenize(text.lower())
                lemmas = []
                for token, pos in pos_tag(tokens):
                    # Map NLTK POS tags to WordNet POS tags
                    pos_tag_map = {'J': 'a', 'N': 'n', 'V': 'v', 'R': 'r'}
                    wordnet_pos = pos_tag_map.get(pos[0], 'n')
                    lemma = lemmatizer.lemmatize(token, pos=wordnet_pos)
                    if len(lemma) > 2:  # Filter out very short words
                        lemmas.append(lemma)
                return lemmas
            except Exception:
                pass
        
        # Final fallback: simple tokenization
        return NLPProcessor.tokenize(text)

    @staticmethod
    def extract_entities(text: str) -> List[Dict[str, str]]:
        """Extract named entities using NER"""
        entities = []
        if not text:
            return entities
        
        # Try spaCy first
        nlp = NLPProcessor._load_spacy_model()
        if nlp:
            try:
                doc = nlp(text)
                for ent in doc.ents:
                    entities.append({
                        'text': ent.text,
                        'label': ent.label_,
                        'start': ent.start_char,
                        'end': ent.end_char
                    })
                return entities
            except Exception:
                pass
        
        # Fallback to NLTK
        if NLTK_AVAILABLE:
            try:
                tokens = word_tokenize(text)
                pos_tags = pos_tag(tokens)
                tree = ne_chunk(pos_tags, binary=False)
                for subtree in tree:
                    if hasattr(subtree, 'label'):
                        entity_text = ' '.join([token for token, pos in subtree.leaves()])
                        entities.append({
                            'text': entity_text,
                            'label': subtree.label(),
                            'start': 0,  # NLTK doesn't provide char positions easily
                            'end': 0
                        })
            except Exception:
                pass
        
        return entities

    @staticmethod
    def extract_keywords(text: str, max_keywords: int = 10) -> List[str]:
        """Extract keywords from text using multiple techniques"""
        keywords = set()
        if not text:
            return []
        
        # Method 1: Extract noun phrases using spaCy
        nlp = NLPProcessor._load_spacy_model()
        if nlp:
            try:
                doc = nlp(text)
                # Extract noun chunks
                for chunk in doc.noun_chunks:
                    if len(chunk.text.split()) <= 3:  # Limit to 3-word phrases
                        keywords.add(chunk.text.lower())
                
                # Extract important nouns and proper nouns
                for token in doc:
                    if token.pos_ in ['NOUN', 'PROPN'] and not token.is_stop:
                        if len(token.text) > 2:
                            keywords.add(token.lemma_.lower())
            except Exception:
                pass
        
        # Method 2: Use TF-IDF if available
        if SKLEARN_AVAILABLE and len(keywords) < max_keywords:
            try:
                # Simple TF-IDF on sentences
                if NLTK_AVAILABLE:
                    try:
                        from nltk.tokenize import sent_tokenize
                        sentences = sent_tokenize(text)
                    except:
                        sentences = [text]
                else:
                    sentences = [text]
                if len(sentences) > 0:
                    vectorizer = TfidfVectorizer(max_features=max_keywords, stop_words='english', ngram_range=(1, 2))
                    tfidf_matrix = vectorizer.fit_transform(sentences)
                    feature_names = vectorizer.get_feature_names_out()
                    # Get top terms
                    for i, sentence in enumerate(sentences):
                        if i < tfidf_matrix.shape[0]:
                            scores = tfidf_matrix[i].toarray()[0]
                            top_indices = scores.argsort()[-max_keywords:][::-1]
                            for idx in top_indices:
                                if scores[idx] > 0:
                                    keywords.add(feature_names[idx])
            except Exception:
                pass
        
        # Method 3: Fallback - extract important words using POS tagging
        if len(keywords) < max_keywords and NLTK_AVAILABLE:
            try:
                tokens = word_tokenize(text.lower())
                pos_tags = pos_tag(tokens)
                for token, pos in pos_tags:
                    if pos.startswith('NN') and len(token) > 3:  # Nouns
                        keywords.add(token)
            except Exception:
                pass
        
        # Convert to list and limit
        keyword_list = list(keywords)[:max_keywords]
        return keyword_list

    @staticmethod
    def extract_concepts(question_text: str, include_options: bool = False, 
                        options: Optional[Dict[str, str]] = None) -> Dict[str, any]:
        """Extract key concepts from a question using all NLP techniques"""
        concepts = {
            'keywords': [],
            'entities': [],
            'lemmas': [],
            'main_concepts': []
        }
        
        if not question_text:
            return concepts
        
        # Extract from question text
        concepts['keywords'] = NLPProcessor.extract_keywords(question_text, max_keywords=15)
        concepts['entities'] = NLPProcessor.extract_entities(question_text)
        concepts['lemmas'] = NLPProcessor.lemmatize(question_text)
        
        # Extract from options if provided
        if include_options and options:
            all_text = question_text
            for opt_key in ['option_a', 'option_b', 'option_c', 'option_d']:
                if opt_key in options:
                    all_text += " " + str(options[opt_key])
            
            # Extract keywords from combined text
            combined_keywords = NLPProcessor.extract_keywords(all_text, max_keywords=20)
            concepts['keywords'].extend(combined_keywords)
            concepts['keywords'] = list(set(concepts['keywords']))[:20]  # Deduplicate and limit
        
        # Identify main concepts (most frequent important terms)
        all_terms = concepts['lemmas'] + [kw.lower() for kw in concepts['keywords']]
        from collections import Counter
        term_freq = Counter(all_terms)
        concepts['main_concepts'] = [term for term, count in term_freq.most_common(10)]
        
        return concepts

    # --- Type mapping for CSV uploads ---
    _TYPE_MAP = {
        'mcq': 'mcq', 'multiple choice': 'mcq', 'mc': 'mcq',
        'fill': 'fill_blank', 'fill_blank': 'fill_blank', 'fill in the blank': 'fill_blank',
        'fill in the blanks': 'fill_blank', 'blank': 'fill_blank', 'fib': 'fill_blank',
        'true_false': 'true_false', 'true/false': 'true_false', 'tf': 'true_false',
        't/f': 'true_false', 'truefalse': 'true_false',
        'match': 'match', 'match the following': 'match', 'matching': 'match',
        'short': 'short_answer', 'short_answer': 'short_answer', 'short answer': 'short_answer',
        'sa': 'short_answer',
    }

    @staticmethod
    def _normalize_question_type(raw_type: str) -> str:
        """Normalize a raw type string from CSV to internal question_type."""
        if not raw_type or str(raw_type).strip().lower() in ('', 'nan', 'none'):
            return 'mcq'
        return NLPProcessor._TYPE_MAP.get(str(raw_type).strip().lower(), 'mcq')

    @staticmethod
    def _build_question_from_row(row, is_pandas=True):
        """Build a question dict from a CSV row (pandas or csv.DictReader)."""
        def g(key, default=''):
            val = row.get(key, default) if not is_pandas else row.get(key, default)
            if is_pandas:
                import math
                try:
                    if val is None or (isinstance(val, float) and math.isnan(val)):
                        return default
                except (TypeError, ValueError):
                    pass
            return str(val).strip() if val else default

        question_text = g('Question', '')
        if not question_text:
            return None

        q_type = NLPProcessor._normalize_question_type(g('Type', ''))

        base = {
            'question_text': question_text,
            'question_type': q_type,
            'bl_level': g('BL Level', '') or NLPProcessor.extract_bl_level_from_text(question_text),
            'topic': g('Topic', '') or NLPProcessor.extract_topic_from_question(question_text),
            'difficulty': g('Difficulty', '') or NLPProcessor.assign_difficulty(question_text),
        }

        if q_type == 'mcq':
            base.update({
                'option_a': g('Option A', ''),
                'option_b': g('Option B', ''),
                'option_c': g('Option C', ''),
                'option_d': g('Option D', ''),
                'correct_answer': (g('Answer', 'A').upper()[:1]) or 'A',
            })
        elif q_type == 'true_false':
            ans_raw = g('Answer', 'T').upper()
            base['correct_answer'] = 'T' if ans_raw.startswith('T') else 'F'
            base['option_a'] = ''
            base['option_b'] = ''
            base['option_c'] = ''
            base['option_d'] = ''
        elif q_type == 'fill_blank':
            base['blank_answer'] = g('Blank Answer', '') or g('Answer', '')
            base['correct_answer'] = ''
            base['option_a'] = ''
            base['option_b'] = ''
            base['option_c'] = ''
            base['option_d'] = ''
        elif q_type == 'match':
            import json as _json
            left_raw = g('Match Left', '[]')
            right_raw = g('Match Right', '[]')
            try:
                left_items = _json.loads(left_raw) if left_raw.startswith('[') else [x.strip() for x in left_raw.split(';') if x.strip()]
            except Exception:
                left_items = [x.strip() for x in left_raw.split(';') if x.strip()]
            try:
                right_items = _json.loads(right_raw) if right_raw.startswith('[') else [x.strip() for x in right_raw.split(';') if x.strip()]
            except Exception:
                right_items = [x.strip() for x in right_raw.split(';') if x.strip()]
            pairs = {}
            for i, l_item in enumerate(left_items):
                if i < len(right_items):
                    pairs[l_item] = right_items[i]
            base['match_left_items'] = left_items
            base['match_right_items'] = right_items
            base['match_correct_pairs'] = pairs
            base['correct_answer'] = ''
            base['option_a'] = ''
            base['option_b'] = ''
            base['option_c'] = ''
            base['option_d'] = ''
        elif q_type == 'short_answer':
            base['short_answer_text'] = g('Model Answer', '') or g('Answer', '')
            base['correct_answer'] = ''
            base['option_a'] = ''
            base['option_b'] = ''
            base['option_c'] = ''
            base['option_d'] = ''

        return base

    @staticmethod
    def process_csv(file_path: str) -> List[Dict]:
        """
        Process CSV file containing questions.
        Expected columns: Question, Option A, Option B, Option C, Option D, Answer, BL Level
        Optional columns: Topic, Difficulty, Type, Blank Answer, Match Left, Match Right, Model Answer
        """
        questions: List[Dict] = []
        try:
            df = pd.read_csv(file_path)
            for _, row in df.iterrows():
                q = NLPProcessor._build_question_from_row(row, is_pandas=True)
                if q:
                    questions.append(q)
        except Exception:
            # Fallback plain csv reader
            with open(file_path, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    q = NLPProcessor._build_question_from_row(row, is_pandas=False)
                    if q:
                        questions.append(q)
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
        """Extract topic from question text using keyword matching and NLP"""
        # First try advanced NLP
        concepts = NLPProcessor.extract_concepts(question_text)
        keywords = [kw.lower() for kw in concepts['keywords']]
        
        topic_keywords = {
            'Data Structures': ['array', 'linked list', 'stack', 'queue', 'tree', 'graph', 'heap', 'binary', 'hash'],
            'Algorithms': ['sort', 'search', 'algorithm', 'complexity', 'recursion', 'dynamic', 'greedy'],
            'Machine Learning': ['learning', 'neural', 'classifier', 'model', 'training', 'gradient', 'regression'],
            'Python': ['python', 'syntax', 'loop', 'function', 'class', 'dictionary', 'list'],
            'Database': ['database', 'sql', 'query', 'table', 'index', 'relational'],
            'Web Development': ['html', 'css', 'javascript', 'http', 'web', 'browser', 'server']
        }
        
        # Check extracted keywords first
        for topic, kws in topic_keywords.items():
            if any(k in keywords for k in kws):
                return topic
        
        # Fallback to simple text matching
        ql = question_text.lower()
        for topic, kws in topic_keywords.items():
            if any(k in ql for k in kws):
                return topic
        return 'General'

    @staticmethod
    def extract_bl_level_from_text(text: str) -> str:
        """Extract Bloom's taxonomy level from text"""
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
        """Assign difficulty based on question characteristics"""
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
        """Generate a random set of questions based on filters"""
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
