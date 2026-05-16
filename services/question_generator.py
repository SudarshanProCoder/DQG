"""
AI-powered question generation service.

Provides a unified ``generate_questions()`` entry-point that cascades through
available AI providers (OpenAI → Gemini → template-based fallback).

All AI clients are **lazily initialised** on first call so a cold-start failure
no longer permanently disables the provider for the whole process.
"""

import json
import os
import re
import random
import time
from typing import List, Dict, Optional

from nlp_processor import NLPProcessor

# ---------------------------------------------------------------------------
# Lazy-loaded AI clients
# ---------------------------------------------------------------------------
_openai_client = None
_gemini_client = None

OPENAI_AVAILABLE: bool = False
GEMINI_AVAILABLE: bool = False
HF_AVAILABLE: bool = False

# Check optional imports at module level (fast)
try:
    from openai import OpenAI  # noqa: F401
    _OPENAI_IMPORT_OK = True
except ImportError:
    _OPENAI_IMPORT_OK = False

try:
    from google import genai  # noqa: F401
    _GEMINI_IMPORT_OK = True
except ImportError:
    _GEMINI_IMPORT_OK = False

try:
    from transformers import pipeline, AutoTokenizer, AutoModelForCausalLM  # noqa: F401
    import torch  # noqa: F401
    _HF_IMPORT_OK = True
except ImportError:
    _HF_IMPORT_OK = False

# Semantic filter (optional)
try:
    from semantic_filter import SemanticFilter, create_semantic_filter
    _SEMANTIC_AVAILABLE = True
except Exception:
    _SEMANTIC_AVAILABLE = False
    create_semantic_filter = None


# ---------------------------------------------------------------------------
# Client helpers (lazy init)
# ---------------------------------------------------------------------------

def _get_openai_client(api_key: str, model: str) -> Optional[object]:
    """Return a ready OpenAI client, or *None* if unavailable."""
    global _openai_client, OPENAI_AVAILABLE
    if not _OPENAI_IMPORT_OK or not api_key:
        OPENAI_AVAILABLE = False
        return None
    if _openai_client is not None:
        OPENAI_AVAILABLE = True
        return _openai_client
    try:
        from openai import OpenAI
        _openai_client = OpenAI(api_key=api_key.strip(), timeout=30.0)
        OPENAI_AVAILABLE = True
        print(f"[INFO] OpenAI client initialised (model: {model})")
        return _openai_client
    except Exception as exc:
        print(f"[WARNING] OpenAI init failed: {exc}")
        OPENAI_AVAILABLE = False
        return None


def _get_gemini_client(api_key: str, model: str) -> Optional[object]:
    """Return a ready Gemini client, or *None* if unavailable."""
    global _gemini_client, GEMINI_AVAILABLE
    if not _GEMINI_IMPORT_OK or not api_key:
        GEMINI_AVAILABLE = False
        return None
    if _gemini_client is not None:
        GEMINI_AVAILABLE = True
        return _gemini_client
    try:
        from google import genai
        os.environ['GEMINI_API_KEY'] = api_key.strip()
        _gemini_client = genai.Client()
        # Quick connectivity test
        _gemini_client.models.generate_content(model=model, contents="ping")
        GEMINI_AVAILABLE = True
        print(f"[INFO] Gemini client initialised (model: {model})")
        return _gemini_client
    except Exception as exc:
        print(f"[WARNING] Gemini init failed: {exc}")
        GEMINI_AVAILABLE = False
        _gemini_client = None
        return None


# ---------------------------------------------------------------------------
# JSON parsing helper
# ---------------------------------------------------------------------------

def _parse_ai_json_response(content: str) -> List[Dict]:
    """Extract a JSON *list* of question dicts from a raw AI response."""
    if not content:
        return []

    json_str: Optional[str] = None

    # 1) ```json ... ```
    m = re.search(r"```json\s*(\[.*?\])\s*```", content, re.DOTALL | re.IGNORECASE)
    if m:
        json_str = m.group(1)
    # 2) ``` ... ```
    if not json_str:
        m = re.search(r"```\s*(\[.*?\])\s*```", content, re.DOTALL)
        if m:
            json_str = m.group(1)
    # 3) Bare array via regex
    if not json_str:
        m = re.search(r"\[\s*\{[\s\S]*?\}\s*\]", content, re.DOTALL)
        if m:
            json_str = m.group(0)
    # 4) Bracket-matching fallback
    if not json_str:
        start = content.find('[')
        if start != -1:
            depth = 0
            for i in range(start, len(content)):
                if content[i] == '[':
                    depth += 1
                elif content[i] == ']':
                    depth -= 1
                    if depth == 0:
                        json_str = content[start:i + 1]
                        break

    if not json_str:
        raise ValueError(f"No JSON array found in AI response (length={len(content)})")

    # Parse
    try:
        data = json.loads(json_str.strip())
    except json.JSONDecodeError:
        # Common fix: collapse whitespace
        data = json.loads(json_str.replace('\n', ' ').replace('\r', ' '))

    if not isinstance(data, list):
        raise ValueError("Parsed JSON is not a list")
    return data


def _validate_questions(raw: List[Dict], bl_level: str, difficulty: str,
                        question_type: str = 'mcq') -> List[Dict]:
    """Validate & normalise raw dicts into clean question dicts."""
    validated = []
    for q in raw:
        if not isinstance(q, dict):
            continue
        if not q.get('question_text'):
            continue

        base = {
            'question_text': str(q['question_text']).strip(),
            'question_type': question_type,
            'bl_level': str(q.get('bl_level', bl_level)).strip(),
            'difficulty': str(q.get('difficulty', difficulty)).strip(),
        }

        if question_type == 'mcq':
            needed = {'option_a', 'option_b', 'option_c', 'option_d', 'correct_answer'}
            if needed - set(q.keys()):
                continue
            base.update({
                'option_a': str(q['option_a']).strip(),
                'option_b': str(q['option_b']).strip(),
                'option_c': str(q['option_c']).strip(),
                'option_d': str(q['option_d']).strip(),
                'correct_answer': str(q['correct_answer']).strip().upper()[:1],
            })
        elif question_type == 'true_false':
            ans = str(q.get('correct_answer', 'T')).strip().upper()
            base['correct_answer'] = 'T' if ans.startswith('T') else 'F'
        elif question_type == 'fill_blank':
            ans = str(q.get('blank_answer', '')).strip()
            if not ans:
                continue
            base['blank_answer'] = ans
        elif question_type == 'match':
            left = q.get('match_left_items', [])
            right = q.get('match_right_items', [])
            pairs = q.get('match_correct_pairs', {})
            if not left or not right:
                continue
            base['match_left_items'] = [str(x).strip() for x in left]
            base['match_right_items'] = [str(x).strip() for x in right]
            base['match_correct_pairs'] = {str(k).strip(): str(v).strip() for k, v in pairs.items()} if isinstance(pairs, dict) else {}
        elif question_type == 'short_answer':
            ans = str(q.get('short_answer_text', '')).strip()
            if not ans:
                continue
            base['short_answer_text'] = ans

        validated.append(base)
    return validated


# ---------------------------------------------------------------------------
# Build the AI prompt (shared by OpenAI & Gemini)
# ---------------------------------------------------------------------------

def _build_prompt(sample_questions, num_questions: int, difficulty: str,
                  bl_level: str, engineering_level: str,
                  question_type: str = 'mcq') -> str:
    # Build context from sample questions
    context = ""
    for i, q in enumerate(sample_questions[:5], 1):
        context += f"Q{i}: {q.question_text}\n"
        q_type = getattr(q, 'question_type', 'mcq') or 'mcq'
        if q_type == 'mcq':
            context += f"A) {q.option_a}  B) {q.option_b}  C) {q.option_c}  D) {q.option_d}\n"
            context += f"Answer: {q.correct_answer}, BL: {q.bl_level}, Difficulty: {q.difficulty}\n\n"
        else:
            context += f"Topic: {q.get('topic', '')}, BL: {q.bl_level}, Difficulty: {q.difficulty}\n\n"

    # Type-specific prompts
    if question_type == 'fill_blank':
        return f"""Generate exactly {num_questions} NEW fill-in-the-blank questions based on these topic examples:

{context}
Requirements:
- Difficulty: {difficulty}
- Bloom's Level: {bl_level}
- Engineering Level: {engineering_level}
- Each question must contain a blank shown as _____ where the student should fill in the answer
- Provide the correct answer that fills the blank
- Make questions unique, practical, and concept-focused
- Use appropriate engineering terminology

Return ONLY a JSON array (no markdown fences, no extra text):
[{{"question_text": "The _____ data structure uses FIFO ordering.", "blank_answer": "queue", "bl_level": "{bl_level}", "difficulty": "{difficulty}"}}]
"""

    elif question_type == 'true_false':
        return f"""Generate exactly {num_questions} NEW true/false statement questions based on these topic examples:

{context}
Requirements:
- Difficulty: {difficulty}
- Bloom's Level: {bl_level}
- Engineering Level: {engineering_level}
- Each item is a statement that is either True or False
- Provide the correct answer as "T" for True or "F" for False
- Mix true and false statements (roughly 50/50)
- Make statements precise and unambiguous
- Use appropriate engineering terminology

Return ONLY a JSON array (no markdown fences, no extra text):
[{{"question_text": "A binary search tree always maintains sorted order.", "correct_answer": "T", "bl_level": "{bl_level}", "difficulty": "{difficulty}"}}]
"""

    elif question_type == 'match':
        return f"""Generate exactly {num_questions} NEW match-the-following questions based on these topic examples:

{context}
Requirements:
- Difficulty: {difficulty}
- Bloom's Level: {bl_level}
- Engineering Level: {engineering_level}
- Each question should have 4 items on the left and 4 corresponding items on the right
- The left items and right items must have a clear one-to-one mapping
- Provide the correct pairs mapping
- Use appropriate engineering terminology

Return ONLY a JSON array (no markdown fences, no extra text):
[{{"question_text": "Match the following data structures with their properties:", "match_left_items": ["Stack", "Queue", "Array", "Linked List"], "match_right_items": ["LIFO", "FIFO", "Random Access", "Dynamic Size"], "match_correct_pairs": {{"Stack": "LIFO", "Queue": "FIFO", "Array": "Random Access", "Linked List": "Dynamic Size"}}, "bl_level": "{bl_level}", "difficulty": "{difficulty}"}}]
"""

    elif question_type == 'short_answer':
        return f"""Generate exactly {num_questions} NEW short-answer questions based on these topic examples:

{context}
Requirements:
- Difficulty: {difficulty}
- Bloom's Level: {bl_level}
- Engineering Level: {engineering_level}
- Each question should require a 1-3 sentence answer
- Provide a concise model answer for each question
- Make questions concept-focused and specific
- Use appropriate engineering terminology

Return ONLY a JSON array (no markdown fences, no extra text):
[{{"question_text": "Explain the difference between a stack and a queue.", "short_answer_text": "A stack follows LIFO (Last In First Out) ordering while a queue follows FIFO (First In First Out) ordering. In a stack, the last element added is the first to be removed, whereas in a queue, the first element added is the first to be removed.", "bl_level": "{bl_level}", "difficulty": "{difficulty}"}}]
"""

    else:  # mcq (default)
        return f"""Generate exactly {num_questions} NEW multiple-choice questions similar to these examples:

{context}
Requirements:
- Difficulty: {difficulty}
- Bloom's Level: {bl_level}
- Engineering Level: {engineering_level}
- Each question must have 4 options (A, B, C, D) and exactly ONE correct answer
- Make questions unique, practical, and scenario-based
- Use appropriate engineering terminology

Return ONLY a JSON array (no markdown fences, no extra text):
[{{"question_text": "...", "option_a": "...", "option_b": "...", "option_c": "...", "option_d": "...", "correct_answer": "A", "bl_level": "{bl_level}", "difficulty": "{difficulty}"}}]
"""


# ---------------------------------------------------------------------------
# Provider-specific generators
# ---------------------------------------------------------------------------

def generate_with_openai(sample_questions, num_questions: int, difficulty: str,
                         bl_level: str, engineering_level: str,
                         api_key: str, model: str,
                         question_type: str = 'mcq') -> List[Dict]:
    """Generate questions via OpenAI."""
    client = _get_openai_client(api_key, model)
    if client is None:
        raise RuntimeError("OpenAI client not available")

    prompt = _build_prompt(sample_questions, num_questions, difficulty,
                           bl_level, engineering_level, question_type)
    t0 = time.time()
    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": "You are an expert question generator. Always respond with valid JSON arrays only."},
            {"role": "user", "content": prompt},
        ],
        temperature=0.8,
        max_tokens=3000,
        timeout=45.0,
    )
    print(f"[DEBUG] OpenAI call completed in {time.time() - t0:.1f}s")
    content = response.choices[0].message.content.strip()
    raw = _parse_ai_json_response(content)
    return _validate_questions(raw, bl_level, difficulty, question_type)[:num_questions]


def generate_with_gemini(sample_questions, num_questions: int, difficulty: str,
                         bl_level: str, engineering_level: str,
                         api_key: str, model: str,
                         question_type: str = 'mcq') -> List[Dict]:
    """Generate questions via Gemini."""
    client = _get_gemini_client(api_key, model)
    if client is None:
        raise RuntimeError("Gemini client not available")

    prompt = _build_prompt(sample_questions, num_questions, difficulty,
                           bl_level, engineering_level, question_type)
    t0 = time.time()
    try:
        response = client.models.generate_content(
            model=model,
            contents=prompt,
            config={"temperature": 0.7, "max_output_tokens": 4096},
        )
    except Exception:
        # Retry without config (some SDK versions don't support it)
        response = client.models.generate_content(model=model, contents=prompt)

    print(f"[DEBUG] Gemini call completed in {time.time() - t0:.1f}s")

    # Extract text from response
    content = ""
    if hasattr(response, 'text'):
        content = response.text if not callable(response.text) else response.text()
    elif hasattr(response, 'candidates') and response.candidates:
        parts = response.candidates[0].content.parts
        content = ''.join(getattr(p, 'text', '') for p in parts)

    if not content:
        raise RuntimeError("Empty response from Gemini API")

    raw = _parse_ai_json_response(content.strip())
    return _validate_questions(raw, bl_level, difficulty, question_type)[:num_questions]


def generate_template_based(sample_questions, num_questions: int, difficulty: str,
                            bl_level: str, engineering_level: str,
                            question_type: str = 'mcq') -> List[Dict]:
    """Deterministic template-based fallback (always works)."""
    if not sample_questions:
        if question_type == 'true_false':
            return [{'question_text': f'{engineering_level} level concepts are fundamental to engineering.',
                     'question_type': 'true_false', 'correct_answer': 'T',
                     'bl_level': bl_level, 'difficulty': difficulty}]
        elif question_type == 'fill_blank':
            return [{'question_text': f'A key concept in {engineering_level} level engineering is _____.',
                     'question_type': 'fill_blank', 'blank_answer': 'fundamentals',
                     'bl_level': bl_level, 'difficulty': difficulty}]
        elif question_type == 'short_answer':
            return [{'question_text': f'What is a key concept in {engineering_level} level engineering?',
                     'question_type': 'short_answer',
                     'short_answer_text': 'Engineering fundamentals include core principles and practices.',
                     'bl_level': bl_level, 'difficulty': difficulty}]
        elif question_type == 'match':
            return [{'question_text': 'Match the following concepts:',
                     'question_type': 'match',
                     'match_left_items': ['Concept A', 'Concept B'],
                     'match_right_items': ['Definition A', 'Definition B'],
                     'match_correct_pairs': {'Concept A': 'Definition A', 'Concept B': 'Definition B'},
                     'bl_level': bl_level, 'difficulty': difficulty}]
        return [{
            'question_text': f'What is a key concept in {engineering_level} level engineering?',
            'question_type': 'mcq',
            'option_a': 'Basic principles', 'option_b': 'Advanced techniques',
            'option_c': 'Complex systems', 'option_d': 'All of the above',
            'correct_answer': 'D', 'bl_level': bl_level, 'difficulty': difficulty,
        }]

    starters = [
        "What is the primary reason for",
        "Which of the following best describes",
        "In the context of",
        "When considering",
        "The main difference between",
        "Which approach is most suitable for",
        "What would be the expected outcome if",
        "Which factor primarily influences",
        "How would you best implement",
        "What is the most effective way to",
    ]
    results = []
    for i in range(num_questions):
        sample = sample_questions[i % len(sample_questions)]
        topic_name = getattr(sample, 'topic', None) or "engineering concepts"

        if question_type == 'true_false':
            results.append({
                'question_text': f"{topic_name} is important at the {engineering_level} level.",
                'question_type': 'true_false', 'correct_answer': 'T',
                'bl_level': bl_level, 'difficulty': difficulty,
            })
        elif question_type == 'fill_blank':
            results.append({
                'question_text': f"In {topic_name}, the key principle is _____.",
                'question_type': 'fill_blank', 'blank_answer': topic_name,
                'bl_level': bl_level, 'difficulty': difficulty,
            })
        elif question_type == 'short_answer':
            results.append({
                'question_text': f"Explain the concept of {topic_name} at the {engineering_level} level.",
                'question_type': 'short_answer',
                'short_answer_text': f'{topic_name} involves understanding core principles and applying them.',
                'bl_level': bl_level, 'difficulty': difficulty,
            })
        elif question_type == 'match':
            results.append({
                'question_text': f"Match the following concepts related to {topic_name}:",
                'question_type': 'match',
                'match_left_items': ['Item 1', 'Item 2'],
                'match_right_items': ['Def 1', 'Def 2'],
                'match_correct_pairs': {'Item 1': 'Def 1', 'Item 2': 'Def 2'},
                'bl_level': bl_level, 'difficulty': difficulty,
            })
        else:  # mcq
            opt_a = getattr(sample, 'option_a', 'Option A') or 'Option A'
            opt_b = getattr(sample, 'option_b', 'Option B') or 'Option B'
            opt_c = getattr(sample, 'option_c', 'Option C') or 'Option C'
            opt_d = getattr(sample, 'option_d', 'Option D') or 'Option D'
            ca = getattr(sample, 'correct_answer', 'A') or 'A'
            results.append({
                'question_text': f"{starters[i % len(starters)]} {topic_name} at the {engineering_level} level?",
                'question_type': 'mcq',
                'option_a': opt_a[:200], 'option_b': opt_b[:200],
                'option_c': opt_c[:200], 'option_d': opt_d[:200],
                'correct_answer': ca if ca in 'ABCD' else 'A',
                'bl_level': bl_level, 'difficulty': difficulty,
            })
    return results


# ---------------------------------------------------------------------------
# Unified entry-point
# ---------------------------------------------------------------------------

def generate_questions(sample_questions, num_questions: int, difficulty: str,
                       bl_level: str, engineering_level: str,
                       openai_api_key: str = '', openai_model: str = 'gpt-4o-mini',
                       gemini_api_key: str = '', gemini_model: str = 'gemini-2.0-flash',
                       similarity_threshold: float = 0.85,
                       question_type: str = 'mcq') -> Dict:
    """
    Try OpenAI → Gemini → template fallback.

    Returns ``{"questions": [...], "provider": "openai|gemini|template", "error": "..."|None}``
    """
    questions: Optional[List[Dict]] = None
    provider = "template"
    error_msg: Optional[str] = None

    # 1) OpenAI
    if openai_api_key:
        try:
            questions = generate_with_openai(
                sample_questions, num_questions, difficulty,
                bl_level, engineering_level, openai_api_key, openai_model,
                question_type=question_type,
            )
            if questions:
                provider = "openai"
                print(f"[INFO] OpenAI generated {len(questions)} {question_type} questions")
        except Exception as exc:
            error_msg = f"OpenAI: {exc}"
            print(f"[WARNING] {error_msg}")

    # 2) Gemini
    if not questions and gemini_api_key:
        try:
            questions = generate_with_gemini(
                sample_questions, num_questions, difficulty,
                bl_level, engineering_level, gemini_api_key, gemini_model,
                question_type=question_type,
            )
            if questions:
                provider = "gemini"
                print(f"[INFO] Gemini generated {len(questions)} {question_type} questions")
        except Exception as exc:
            error_msg = f"Gemini: {exc}"
            print(f"[WARNING] {error_msg}")

    # 3) Template fallback
    if not questions:
        questions = generate_template_based(
            sample_questions, num_questions, difficulty, bl_level, engineering_level,
            question_type=question_type,
        )
        provider = "template"
        print(f"[INFO] Template fallback generated {len(questions)} {question_type} questions")

    return {
        "questions": questions or [],
        "provider": provider,
        "error": error_msg,
    }


def get_provider_status(openai_key: str, gemini_key: str) -> Dict[str, bool]:
    """Return a dict of which providers are potentially available."""
    return {
        "openai": bool(_OPENAI_IMPORT_OK and openai_key),
        "gemini": bool(_GEMINI_IMPORT_OK and gemini_key),
        "hf": _HF_IMPORT_OK,
        "template": True,
    }

