"""
Student blueprint – all /student/* routes plus shared AI helpers (MongoDB version).
"""
from flask import (
    Blueprint, render_template, request, redirect,
    url_for, flash, session, jsonify, current_app,
)
from datetime import datetime, timedelta
from collections import defaultdict
import os
import random

from database import (
    Users, Questions, Tests, Assignments, Answers, Results,
)

student_bp = Blueprint('student', __name__, url_prefix='/student')


def _student_required():
    if 'user_id' not in session or session.get('role') != 'student':
        flash('Access denied', 'error')
        return redirect(url_for('auth.login'))
    return None


# ---------- Dashboard ----------

@student_bp.route('/dashboard')
def student_dashboard():
    denied = _student_required()
    if denied:
        return denied

    uid = session['user_id']
    total_assigned = len(Assignments.find_by_student(uid, is_completed=False))
    total_completed = Results.count_by_student(uid)
    avg_score = Results.avg_percentage_by_student(uid)

    last_7 = [(datetime.utcnow() - timedelta(days=6 - i)).date() for i in range(7)]
    labels, daily_scores = [], []
    all_results = Results.find_by_student(uid)
    for d in last_7:
        day_results = [r for r in all_results
                       if r.get('completed_at') and r['completed_at'].date() == d]
        labels.append(d.strftime('%m/%d'))
        if day_results:
            daily_scores.append(round(sum(r['percentage'] for r in day_results) / len(day_results), 2))
        else:
            daily_scores.append(0)

    topic_dist = defaultdict(int)
    answers = Answers.find_by_student_with_questions(uid)
    if answers:
        for a in answers:
            q = a.get('question')
            topic_dist[(q.get('topic') if q else None) or 'General'] += 1
    else:
        for q in Questions.find_by_creator(uid, limit=50):
            topic_dist[q.get('topic') or 'General'] += 1

    results = Results.find_by_student(uid, sort=[('completed_at', -1)], limit=10)
    for r in results:
        if not r.get('test'):
            r['test'] = Tests.find_by_id(r.get('test_id', ''))
    return render_template(
        'student/dashboard.html',
        kpi_total_assigned=total_assigned,
        kpi_total_completed=total_completed,
        kpi_avg_score=avg_score,
        results=results,
        chart_line_labels=labels,
        chart_line_scores=daily_scores,
        chart_topic_labels=list(topic_dist.keys()),
        chart_topic_values=list(topic_dist.values()),
    )


# ---------- Profile ----------

@student_bp.route('/profile', methods=['GET', 'POST'])
def student_profile():
    denied = _student_required()
    if denied:
        return denied
    user = Users.find_by_id(session['user_id'])

    if request.method == 'POST':
        updates = {
            'full_name': request.form.get('full_name', '').strip(),
            'prn': request.form.get('prn', '').strip(),
            'roll_no': request.form.get('roll_no', '').strip(),
            'class_name': request.form.get('class_name', '').strip(),
            'branch': request.form.get('branch', '').strip(),
            'phone_no': request.form.get('phone_no', '').strip(),
            'mentor_name': request.form.get('mentor_name', '').strip(),
        }

        if 'profile_image' in request.files:
            file = request.files['profile_image']
            if file and file.filename:
                allowed = {'png', 'jpg', 'jpeg', 'gif', 'webp'}
                ext = file.filename.rsplit('.', 1)[1].lower() if '.' in file.filename else ''
                if ext in allowed:
                    upload_dir = os.path.join(current_app.root_path, 'static', 'uploads', 'profiles')
                    os.makedirs(upload_dir, exist_ok=True)
                    fname = f"profile_{user.id}_{datetime.now().strftime('%Y%m%d%H%M%S')}.{ext}"
                    file.save(os.path.join(upload_dir, fname))
                    if user.get('profile_image'):
                        old = os.path.join(current_app.root_path, 'static',
                                           user['profile_image'].lstrip('/'))
                        if os.path.exists(old):
                            try:
                                os.remove(old)
                            except Exception:
                                pass
                    updates['profile_image'] = f"/static/uploads/profiles/{fname}"

        Users.update(session['user_id'], updates)
        flash('Profile updated successfully!', 'success')
        return redirect(url_for('student.student_profile'))

    return render_template('student/profile.html', user=user)


# ---------- Assignments ----------

@student_bp.route('/assignments')
def student_assignments():
    denied = _student_required()
    if denied:
        return denied
    assignments = Assignments.find_by_student(session['user_id'], is_completed=False)
    # Attach test info (with question count for templates)
    for a in assignments:
        test = Tests.find_by_id(a.get('test_id', ''))
        if test:
            # Add test_questions length for template compat
            test['test_questions'] = test.get('question_ids', [])
        a['test'] = test
    return render_template('student/assignments.html', assignments=assignments)


# ---------- Take Test ----------

def _select_questions_for_student(test, student_id):
    """
    Select questions for a student based on test settings (balanced or random).
    Ensures a "proper" distribution across Bloom's levels if enabled.
    """
    import hashlib
    if not test:
        return []
    
    k = int(test.get('num_questions', 10))
    
    # 1. Fetch the pool based on criteria (or fall back to fixed IDs)
    filters = test.get('filters')
    if filters:
        # Re-query based on current criteria (Truly Dynamic)
        pool_docs = Questions.find_by_creator(
            test.get('teacher_id'),
            topic=filters.get('topic'),
            bl_level=filters.get('bl_levels'),
            difficulty=filters.get('difficulty'),
            question_type=filters.get('question_types')
        )
    else:
        # Fallback to fixed question IDs
        pool_docs = Questions.find_by_ids(test.get('question_ids', []))

    if not pool_docs:
        return []

    # Use a stable seed for consistent student experience
    seed_str = f"{student_id}_{test.id}"
    seed = int(hashlib.md5(seed_str.encode()).hexdigest(), 16)
    rng = random.Random(seed)

    # 2. Handle Balanced Distribution
    if test.get('balanced_dist'):
        from collections import defaultdict
        by_level = defaultdict(list)
        for q in pool_docs:
            by_level[q.get('bl_level', 'Remember')].append(q.id)
        
        # Determine which levels we should be picking from
        selected_levels = filters.get('bl_levels') if filters and isinstance(filters.get('bl_levels'), list) else list(by_level.keys())
        # If 'All' or no specific levels selected, use all available levels in the pool
        if not selected_levels or 'All' in selected_levels:
            selected_levels = sorted(list(by_level.keys()))
            
        num_levels = len(selected_levels)
        if num_levels > 0:
            quota = k // num_levels
            remainder = k % num_levels
            
            final_ids = []
            # First pass: take the quota from each level
            for level in selected_levels:
                level_pool = by_level.get(level, [])
                rng.shuffle(level_pool)
                take = quota + (1 if remainder > 0 else 0)
                if remainder > 0: remainder -= 1
                final_ids.extend(level_pool[:take])
            
            # Second pass: if some levels didn't have enough, fill from remaining pool
            if len(final_ids) < k:
                all_ids_in_pool = [q.id for q in pool_docs]
                remaining_candidates = [i for i in all_ids_in_pool if i not in final_ids]
                rng.shuffle(remaining_candidates)
                final_ids.extend(remaining_candidates[:k - len(final_ids)])
                
            return final_ids[:k]

    # 3. Simple Random (Standard logic)
    pool_ids = [q.id for q in pool_docs]
    rng.shuffle(pool_ids)
    return pool_ids[:min(k, len(pool_ids))]


@student_bp.route('/test/<assignment_id>', methods=['GET', 'POST'])
def take_test(assignment_id):
    denied = _student_required()
    if denied:
        return denied
    assignment = Assignments.find_by_id(assignment_id)
    if not assignment:
        flash('Assignment not found', 'error')
        return redirect(url_for('student.student_dashboard'))
    if assignment.get('student_id') != session['user_id']:
        flash('Access denied', 'error')
        return redirect(url_for('student.student_dashboard'))
    if assignment.get('is_completed'):
        flash('Test already completed', 'error')
        return redirect(url_for('student.student_dashboard'))

    test = Tests.find_by_id(assignment.get('test_id', ''))
    assignment['test'] = test  # Attach for template access (assignment.test.title)
    
    selected_ids = _select_questions_for_student(test, assignment.get('student_id', ''))
    total = len(selected_ids)

    if request.method == 'POST':
        # --- Tab-switch anti-cheat data ---
        tab_switch_count = int(request.form.get('tab_switch_count', 0) or 0)
        tab_switch_log_raw = request.form.get('tab_switch_log', '[]')
        try:
            import json as _json
            tab_switch_log = _json.loads(tab_switch_log_raw) if tab_switch_log_raw else []
        except Exception:
            tab_switch_log = []

        correct = 0
        for qid in selected_ids:
            q = Questions.find_by_id(qid)
            if not q:
                continue
            q_type = q.get('question_type', 'mcq') or 'mcq'
            is_correct = False
            student_answer = ''
            match_answer = None
            similarity_score = None

            if q_type == 'mcq':
                student_answer = (request.form.get(f'question_{qid}', '') or '').upper()[:1]
                is_correct = student_answer == (q.get('correct_answer', '') or '')
            elif q_type == 'true_false':
                student_answer = (request.form.get(f'question_{qid}', '') or '').upper()[:1]
                is_correct = student_answer == (q.get('correct_answer', '') or '')
            elif q_type == 'fill_blank':
                student_answer = (request.form.get(f'question_{qid}', '') or '').strip()
                correct_ans = (q.get('blank_answer', '') or '').strip()
                is_correct = student_answer.lower() == correct_ans.lower()
            elif q_type == 'match':
                import json as _json
                left_items = q.get('match_left_items', [])
                correct_pairs = q.get('match_correct_pairs', {})
                match_answer = {}
                matched = 0
                for item in left_items:
                    student_val = (request.form.get(f'match_{qid}_{item}', '') or '').strip()
                    match_answer[item] = student_val
                    if correct_pairs.get(item, '') == student_val:
                        matched += 1
                is_correct = matched == len(left_items) if left_items else False
                student_answer = _json.dumps(match_answer)
            elif q_type == 'short_answer':
                student_answer = (request.form.get(f'question_{qid}', '') or '').strip()
                model_answer = (q.get('short_answer_text', '') or '').strip()
                if student_answer and model_answer:
                    try:
                        from semantic_filter import SemanticFilter
                        sf = SemanticFilter()
                        similarity_score = sf.compute_similarity(student_answer, model_answer)
                        is_correct = similarity_score >= 0.75
                    except Exception:
                        is_correct = student_answer.lower().strip() == model_answer.lower().strip()
                        similarity_score = 1.0 if is_correct else 0.0

            if is_correct:
                correct += 1

            answer_doc = {
                'assignment_id': assignment.id,
                'question_id': qid,
                'student_answer': student_answer,
                'is_correct': is_correct,
            }
            if match_answer is not None:
                answer_doc['match_answer'] = match_answer
            if similarity_score is not None:
                answer_doc['similarity_score'] = similarity_score
            Answers.insert(answer_doc)

        pct = round((correct / total * 100) if total else 0.0, 2)
        result_id = Results.insert({
            'assignment_id': assignment.id,
            'student_id': session['user_id'],
            'test_id': assignment.get('test_id', ''),
            'score': correct,
            'total_questions': total,
            'percentage': pct,
            'time_taken': None,
            'tab_switch_count': tab_switch_count,
            'tab_switch_log': tab_switch_log,
        })
        Assignments.update(assignment.id, {
            'is_completed': True,
            'completed_at': datetime.utcnow(),
        })
        flash('Test submitted successfully!', 'success')
        return redirect(url_for('student.view_result', result_id=result_id))

    questions = Questions.find_by_ids(selected_ids)
    return render_template('student/take_test.html', assignment=assignment, questions=questions)


# ---------- Results ----------

@student_bp.route('/result/<result_id>')
def view_result(result_id):
    denied = _student_required()
    if denied:
        return denied
    result = Results.find_by_id(result_id)
    if not result:
        flash('Result not found', 'error')
        return redirect(url_for('student.student_dashboard'))
    if result.get('student_id') != session['user_id']:
        flash('Access denied', 'error')
        return redirect(url_for('student.student_dashboard'))
    answers = Answers.find_by_assignment(result.get('assignment_id', ''))
    # Attach question info
    for a in answers:
        a['question'] = Questions.find_by_id(a.get('question_id', ''))
    return render_template('student/results.html', result=result, answers=answers)


# ---------- AI Assistant ----------

@student_bp.route('/ai_assistant')
def student_ai_assistant():
    denied = _student_required()
    if denied:
        return denied

    uid = session['user_id']
    answers = Answers.find_by_student_with_questions(uid)

    topic_stats, bl_stats, difficulty_stats = {}, {}, {}

    def add_stat(bucket, key, is_correct):
        key = key or 'General'
        if key not in bucket:
            bucket[key] = {'attempts': 0, 'correct': 0}
        bucket[key]['attempts'] += 1
        bucket[key]['correct'] += 1 if is_correct else 0

    for a in answers:
        q = a.get('question')
        add_stat(topic_stats, (q.get('topic') if q else None) or 'General', a.get('is_correct', False))
        add_stat(bl_stats, (q.get('bl_level') if q else None) or 'Remember', a.get('is_correct', False))
        add_stat(difficulty_stats, (q.get('difficulty') if q else None) or 'Medium', a.get('is_correct', False))

    def to_accuracy_list(bucket):
        data = []
        for key, v in bucket.items():
            attempts = max(1, v['attempts'])
            acc = round((v['correct'] / attempts) * 100, 1)
            data.append({'key': key, 'attempts': v['attempts'], 'correct': v['correct'], 'accuracy': acc})
        data.sort(key=lambda x: (x['accuracy'], -x['attempts']))
        return data

    topic_list = to_accuracy_list(topic_stats)
    bl_list = to_accuracy_list(bl_stats)
    diff_list = to_accuracy_list(difficulty_stats)

    weak_topics = [t for t in topic_list if t['attempts'] >= 3][:5]
    recommendations = [
        {
            'title': f"Revise: {wt['key']}",
            'detail': f"Accuracy {wt['accuracy']}% over {wt['attempts']} attempts. Focus here.",
        }
        for wt in weak_topics
    ]

    charts = {
        'topicAccuracy': {'labels': [t['key'] for t in topic_list], 'values': [t['accuracy'] for t in topic_list]},
        'blAccuracy': {'labels': [b['key'] for b in bl_list], 'values': [b['accuracy'] for b in bl_list]},
        'difficultyAccuracy': {'labels': [d['key'] for d in diff_list], 'values': [d['accuracy'] for d in diff_list]},
    }

    total_attempts = sum(t['attempts'] for t in topic_list)
    total_correct = sum(t['correct'] for t in topic_list)
    overall_accuracy = round((total_correct / max(1, total_attempts)) * 100, 1)

    kpis = {
        'overall_accuracy': overall_accuracy,
        'total_attempts': total_attempts,
        'topics_mastered': len([t for t in topic_list if t['accuracy'] >= 80 and t['attempts'] >= 3]),
    }

    return render_template('student/ai_assistant.html', kpis=kpis,
                           topic_list=topic_list, bl_list=bl_list, diff_list=diff_list,
                           recommendations=recommendations, charts=charts)


# ---------- AI Chat ----------

@student_bp.route('/ai_chat')
def student_ai_chat():
    denied = _student_required()
    if denied:
        return denied
    return render_template('student/ai_chat.html')


# ---------- Revision ----------

def _summarize_points(text, max_words=60):
    cfg = current_app.config
    gemini_key = cfg.get('GEMINI_API_KEY', '')
    gemini_model = cfg.get('GEMINI_MODEL_NAME', 'gemini-2.0-flash')

    if gemini_key:
        try:
            from services.question_generator import _get_gemini_client
            client = _get_gemini_client(gemini_key, gemini_model)
            if client:
                prompt = "Summarize the key idea in 2-3 short bullet points for revision.\n\n" + text
                resp = client.models.generate_content(model=gemini_model, contents=prompt)
                summary = (getattr(resp, 'text', '') or '').strip()
                if summary:
                    return summary
        except Exception as e:
            print(f"[WARNING] Revision summary failed: {e}")

    return 'Key points: ' + (text[:220] + ('...' if len(text) > 220 else ''))


@student_bp.route('/revision')
def student_revision():
    denied = _student_required()
    if denied:
        return denied

    uid = session['user_id']
    answers = Answers.find_by_student_with_questions(uid)

    # Filter to incorrect only, most recent first
    incorrect = [a for a in answers if not a.get('is_correct', True)]
    incorrect.sort(key=lambda x: x.get('answered_at', datetime.min), reverse=True)

    seen = set()
    cards = []
    for a in incorrect:
        qid = a.get('question_id', '')
        if qid in seen:
            continue
        seen.add(qid)
        q = a.get('question')
        if not q:
            continue
        core_text = f"Question: {q.get('question_text', '')}\nIncorrect. Correct answer: {q.get('correct_answer', '')}."
        summary = _summarize_points(core_text, max_words=60)
        cards.append({
            'question': q.get('question_text', ''),
            'summary': summary,
            'correct': q.get('correct_answer', ''),
            'topic': q.get('topic') or 'General',
            'bl': q.get('bl_level') or 'Remember',
            'difficulty': q.get('difficulty') or 'Medium',
        })
        if len(cards) >= 30:
            break

    return render_template('student/revision.html', cards=cards)


# ---------- Ask AI (API endpoint, shared) ----------

@student_bp.route('/ask_ai', methods=['POST'])
def ask_ai():
    if 'user_id' not in session:
        return jsonify({'error': 'unauthorized'}), 403

    data = request.get_json(silent=True) or {}
    prompt_text = (data.get('prompt') or '').strip()
    context = (data.get('context') or '').strip()
    if not prompt_text:
        return jsonify({'error': 'empty prompt'}), 400

    cfg = current_app.config
    gemini_key = cfg.get('GEMINI_API_KEY', '')
    gemini_model = cfg.get('GEMINI_MODEL_NAME', 'gemini-2.0-flash')

    system = "You are a concise AI mentor for students. Explain clearly with simple examples."
    final = f"{system}\n\nQuestion: {prompt_text}\n\nContext: {context}\n\nAnswer in 3-6 sentences."

    if gemini_key:
        try:
            from services.question_generator import _get_gemini_client
            client = _get_gemini_client(gemini_key, gemini_model)
            if client:
                resp = client.models.generate_content(model=gemini_model, contents=final)
                text = (getattr(resp, 'text', '') or '').strip()
                if text:
                    return jsonify({'answer': text})
        except Exception as e:
            return jsonify({'answer': f"Sorry, an error occurred: {e}"})

    return jsonify({'answer': 'AI assistant is not configured. Please set up API keys.'})
