"""
Teacher blueprint – all /teacher/* routes (MongoDB version).
"""
from flask import (
    Blueprint, render_template, request, redirect,
    url_for, flash, session, jsonify, send_file,
    current_app,
)
from werkzeug.utils import secure_filename
from datetime import datetime, timedelta
from collections import defaultdict
from bson import ObjectId
import os
import re
import io
import csv
import random

from database import (
    Users, Questions, Tests, Assignments, Answers, Results,
)
from nlp_processor import NLPProcessor
from services.question_generator import generate_questions, get_provider_status

teacher_bp = Blueprint('teacher', __name__, url_prefix='/teacher')

ALLOWED_EXTENSIONS = {'csv', 'pdf'}


def _teacher_required():
    """Return a redirect response if not logged in as teacher, else None."""
    if 'user_id' not in session or session.get('role') != 'teacher':
        flash('Access denied', 'error')
        return redirect(url_for('auth.login'))
    return None


# ---------- Dashboard ----------

@teacher_bp.route('/dashboard')
def teacher_dashboard():
    denied = _teacher_required()
    if denied:
        return denied

    uid = session['user_id']
    tests = Tests.find_by_teacher(uid, sort=[('created_at', -1)])
    total_questions = Questions.count_by_creator(uid)
    total_students = Users.count_by_role('student')
    recent_results = Results.find_by_teacher(uid, sort=[('completed_at', -1)], limit=10)

    # Attach student & test info to recent results
    for r in recent_results:
        if not r.get('student'):
            r['student'] = Users.find_by_id(r.get('student_id', ''))
        if not r.get('test'):
            r['test'] = Tests.find_by_id(r.get('test_id', ''))

    questions = Questions.find_by_creator(uid)
    topic_dist = defaultdict(int)
    bl_dist = defaultdict(int)
    difficulty_dist = defaultdict(int)
    for q in questions:
        topic_dist[q.get('topic') or 'General'] += 1
        bl_dist[q.get('bl_level', 'Remember')] += 1
        difficulty_dist[q.get('difficulty') or 'Medium'] += 1

    all_results = Results.find_by_teacher(uid, sort=[('completed_at', 1)])
    performance_data = defaultdict(list)
    for i in range(7):
        date = (datetime.utcnow() - timedelta(days=6 - i)).date()
        day_results = [r for r in all_results
                       if r.get('completed_at') and r['completed_at'].date() == date]
        performance_data['dates'].append(date.strftime('%m/%d'))
        if day_results:
            performance_data['scores'].append(
                round(sum(r['percentage'] for r in day_results) / len(day_results), 2))
        else:
            performance_data['scores'].append(0)

    return render_template(
        'teacher/dashboard.html',
        tests=tests,
        total_questions=total_questions,
        total_students=total_students,
        recent_results=recent_results,
        topic_dist=dict(topic_dist),
        bl_dist=dict(bl_dist),
        difficulty_dist=dict(difficulty_dist),
        performance_data=dict(performance_data),
    )


# ---------- Upload Questions ----------

@teacher_bp.route('/upload', methods=['GET', 'POST'])
def upload_questions():
    denied = _teacher_required()
    if denied:
        return denied

    uid = session['user_id']

    if request.method == 'POST':
        file = request.files.get('file')
        folder_name = request.form.get('folder_name', '').strip()

        if not file or file.filename == '':
            flash('No file selected', 'error')
            return redirect(request.url)
        if not folder_name:
            flash('Please provide a folder/category name', 'error')
            return redirect(request.url)
        ext = file.filename.rsplit('.', 1)[1].lower() if '.' in file.filename else ''
        if ext not in ALLOWED_EXTENSIONS:
            flash('Invalid file type. Upload CSV or PDF.', 'error')
            return redirect(request.url)

        # Subfolder logic
        existing_topics = Questions.find_by_topic_prefix(uid, folder_name)
        final_folder = folder_name
        if existing_topics:
            main_exists = folder_name in existing_topics
            nums = []
            for t in existing_topics:
                if t != folder_name and t.startswith(f'{folder_name}/'):
                    part = t.replace(f'{folder_name}/', '')
                    if part.isdigit():
                        nums.append(int(part))
            if nums:
                final_folder = f'{folder_name}/{max(nums) + 1}'
            elif main_exists:
                final_folder = f'{folder_name}/1'

        filename = secure_filename(file.filename)
        upload_dir = current_app.config['UPLOAD_FOLDER']
        os.makedirs(upload_dir, exist_ok=True)
        file_path = os.path.join(upload_dir, filename)
        file.save(file_path)

        processor = NLPProcessor()
        if filename.lower().endswith('.csv'):
            questions_data = processor.process_csv(file_path)
        else:
            questions_data = processor.process_pdf(file_path)

        added = 0
        for q in questions_data:
            if Questions.find_one_by_text(q['question_text'], uid):
                continue
            doc = {
                'question_text': q['question_text'],
                'question_type': q.get('question_type', 'mcq'),
                'option_a': q.get('option_a', ''),
                'option_b': q.get('option_b', ''),
                'option_c': q.get('option_c', ''),
                'option_d': q.get('option_d', ''),
                'correct_answer': q.get('correct_answer', ''),
                'bl_level': q.get('bl_level', 'Remember'),
                'topic': final_folder,
                'difficulty': q.get('difficulty', 'Medium'),
                'creator_id': uid,
            }
            # Store type-specific fields
            for extra in ('blank_answer', 'match_left_items', 'match_right_items',
                          'match_correct_pairs', 'short_answer_text'):
                if extra in q:
                    doc[extra] = q[extra]
            Questions.insert(doc)
            added += 1
        try:
            os.remove(file_path)
        except Exception:
            pass
        flash(f'Successfully uploaded {added} questions to folder "{final_folder}"!', 'success')
        return redirect(url_for('teacher.upload_questions'))

    questions = Questions.find_by_creator(uid, sort=[('created_at', -1)])
    return render_template('teacher/upload_questions.html', questions=questions)


# ---------- Create Test ----------

@teacher_bp.route('/create_test', methods=['GET', 'POST'])
def create_test():
    denied = _teacher_required()
    if denied:
        return denied

    uid = session['user_id']
    available_topics = [t for t in Questions.distinct_field('topic', uid) if t]
    available_bl = [b for b in Questions.distinct_field('bl_level', uid) if b]
    available_diff = [d for d in Questions.distinct_field('difficulty', uid) if d]

    available_types = [t for t in Questions.distinct_field('question_type', uid) if t]
    if not available_types:
        available_types = ['mcq']

    if request.method == 'POST':
        title = request.form.get('title')
        description = request.form.get('description')
        num_questions = int(request.form.get('num_questions', 10))
        bl_levels = request.form.getlist('bl_levels')
        difficulty = request.form.get('difficulty', 'All')
        topic = request.form.get('topic', 'All')
        question_types = request.form.getlist('question_types') or None

        pool = Questions.find_by_creator(uid, topic=topic, bl_level=bl_levels if bl_levels else 'All',
                                         difficulty=difficulty,
                                         question_type=question_types if question_types else None)
        q_ids = [q.id for q in pool]
        balanced_dist = request.form.get('balanced_dist') == 'on'

        test_id = Tests.insert({
            'title': title,
            'description': description,
            'teacher_id': uid,
            'num_questions': num_questions,
            'question_ids': q_ids,
            'balanced_dist': balanced_dist,
            'filters': {
                'topic': topic,
                'bl_levels': bl_levels if bl_levels else 'All',
                'difficulty': difficulty,
                'question_types': question_types
            }
        })

        flash('Test created successfully!', 'success')
        return redirect(url_for('teacher.assign_test', test_id=test_id))

    return render_template(
        'teacher/create_test.html',
        available_topics=sorted(available_topics),
        available_bl_levels=sorted(available_bl),
        available_difficulties=sorted(available_diff),
        available_types=sorted(available_types),
    )


# ---------- Assign Test ----------

@teacher_bp.route('/assign/<test_id>', methods=['GET', 'POST'])
def assign_test(test_id):
    denied = _teacher_required()
    if denied:
        return denied
    test = Tests.find_by_id(test_id)
    if not test:
        flash('Test not found', 'error')
        return redirect(url_for('teacher.teacher_dashboard'))
    if test.get('teacher_id') != session['user_id']:
        flash('Access denied', 'error')
        return redirect(url_for('teacher.teacher_dashboard'))

    if request.method == 'POST':
        try:
            num_q = request.form.get('num_questions', type=int)
            if num_q and num_q > 0:
                Tests.update(test_id, {'num_questions': num_q})
        except Exception:
            pass
        for sid in request.form.getlist('student_ids'):
            # Only skip if student already has an active (non-completed) assignment
            if Assignments.find_one(test_id, sid, is_completed=False):
                continue
            Assignments.insert({
                'test_id': test_id,
                'student_id': sid,
                'due_date': datetime.utcnow(),
            })
        flash('Test assigned successfully!', 'success')
        return redirect(url_for('teacher.teacher_dashboard'))

    students = Users.find_by_role('student')
    assigned_ids = [a.get('student_id') for a in Assignments.find_by_test(test_id)]
    return render_template('teacher/assign_test.html', test=test, students=students, assigned_student_ids=assigned_ids)


# ---------- Assignments list ----------

@teacher_bp.route('/assignments')
def teacher_assignments():
    denied = _teacher_required()
    if denied:
        return denied
    tests = Tests.find_by_teacher(session['user_id'], sort=[('created_at', -1)])
    assigned_counts = {t.id: Assignments.count_by_test(t.id) for t in tests}
    return render_template('teacher/assignments.html', tests=tests, assigned_counts=assigned_counts)


# ---------- Delete Test ----------

@teacher_bp.route('/delete_test/<test_id>', methods=['POST'])
def delete_test(test_id):
    denied = _teacher_required()
    if denied:
        return denied
    test = Tests.find_by_id(test_id)
    if not test:
        flash('Test not found', 'error')
        return redirect(url_for('teacher.teacher_assignments'))
    if test.get('teacher_id') != session['user_id']:
        flash('Access denied', 'error')
        return redirect(url_for('teacher.teacher_assignments'))
    try:
        title = test.get('title', '')
        Tests.delete(test_id)
        flash(f'Test "{title}" deleted successfully!', 'success')
    except Exception as e:
        flash(f'Error deleting test: {e}', 'error')
    return redirect(url_for('teacher.teacher_assignments'))


# ---------- Create Question Paper ----------

@teacher_bp.route('/create_question_paper', methods=['GET', 'POST'])
def create_question_paper():
    denied = _teacher_required()
    if denied:
        return denied

    uid = session['user_id']
    tests = Tests.find_by_teacher(uid, sort=[('created_at', -1)])

    if request.method == 'POST':
        test_id = request.form.get('test_id')
        num_questions = int(request.form.get('num_questions', 10))
        marks_per_question = float(request.form.get('marks_per_question', 1.0))
        num_or_questions = int(request.form.get('num_or_questions', 0))
        or_marks = float(request.form.get('or_marks_per_question', 1.0))
        subject = request.form.get('subject', '')
        semester = request.form.get('semester', '')
        date = request.form.get('date', datetime.now().strftime('%Y-%m-%d'))
        time_duration = request.form.get('time_duration', '2 hours')

        test = Tests.find_by_id(test_id)
        if not test or test.get('teacher_id') != uid:
            flash('Access denied', 'error')
            return redirect(url_for('teacher.create_question_paper'))

        q_ids = test.get('question_ids', [])
        all_qs = Questions.find_by_ids(q_ids)

        if len(all_qs) < num_questions:
            flash(f'Only {len(all_qs)} questions available.', 'error')
            return redirect(url_for('teacher.create_question_paper'))

        selected = random.sample(all_qs, num_questions)
        remaining = [q for q in all_qs if q not in selected]
        or_qs = random.sample(remaining, num_or_questions) if num_or_questions > 0 and len(remaining) >= num_or_questions else []

        bl_dist = defaultdict(int)
        for q in selected + or_qs:
            bl_dist[q.get('bl_level', 'Remember')] += 1

        total_marks = num_questions * marks_per_question + num_or_questions * or_marks

        return render_template(
            'teacher/question_paper.html',
            test=test, questions=selected, or_questions=or_qs,
            marks_per_question=marks_per_question, or_marks_per_question=or_marks,
            total_marks=total_marks, subject=subject, semester=semester,
            date=date, time_duration=time_duration,
            bl_distribution=dict(bl_dist), college_name="Shah and Anchor",
        )

    return render_template('teacher/create_question_paper.html', tests=tests,
                           date_today=datetime.now().strftime('%Y-%m-%d'))


# ---------- Monitor ----------

@teacher_bp.route('/monitor')
def teacher_monitor():
    denied = _teacher_required()
    if denied:
        return denied
    tests = Tests.find_by_teacher(session['user_id'], sort=[('created_at', -1)])
    test_id = request.args.get('test_id')
    return render_template('teacher/monitor.html', tests=tests, selected_test_id=test_id)


@teacher_bp.route('/monitor_data')
def teacher_monitor_data():
    if 'user_id' not in session or session.get('role') != 'teacher':
        return jsonify({'error': 'unauthorized'}), 403

    teacher_id = session['user_id']
    test_id = request.args.get('test_id')

    assignments = Assignments.find_by_tests_teacher(teacher_id, test_id=test_id)

    data = {'not_started': [], 'in_progress': [], 'completed': []}
    a_ids = [a.id for a in assignments]
    answers_map = Answers.count_by_assignments(a_ids) if a_ids else {}

    results_map = {}
    for a_id in a_ids:
        res = Results.find_by_assignment(a_id)
        if res:
            results_map[a_id] = res

    for a in assignments:
        student = Users.find_by_id(a.get('student_id', ''))
        obj = {
            'student': student.username if student else 'Unknown',
            'email': student.email if student else '',
            'assignment_id': a.id,
            'test_id': a.get('test_id', ''),
            'due_date': a['due_date'].isoformat() if a.get('due_date') else None,
        }
        if a.get('is_completed') or a.id in results_map:
            res = results_map.get(a.id)
            obj['score'] = round(float(res['percentage']), 2) if res and res.get('percentage') else None
            data['completed'].append(obj)
        elif answers_map.get(a.id, 0) > 0:
            data['in_progress'].append(obj)
        else:
            data['not_started'].append(obj)

    leaderboard = Results.leaderboard(teacher_id)
    return jsonify({'status': data, 'leaderboard': leaderboard})


# ---------- Students ----------

@teacher_bp.route('/students')
def teacher_students():
    denied = _teacher_required()
    if denied:
        return denied
    students = Users.find_by_role('student', sort=[('created_at', -1)])
    return render_template('teacher/students.html', students=students, total=len(students))


@teacher_bp.route('/student/<student_id>')
def teacher_view_student(student_id):
    denied = _teacher_required()
    if denied:
        return denied
    student = Users.find_by_id(student_id)
    if not student or student.get('role') != 'student':
        flash('Invalid student', 'error')
        return redirect(url_for('teacher.teacher_students'))
    results = Results.find_by_student(student_id, sort=[('completed_at', -1)], limit=10)
    for r in results:
        if not r.get('test'):
            r['test'] = Tests.find_by_id(r.get('test_id', ''))
    total_tests = Results.count_by_student(student_id)
    avg_score = Results.avg_percentage_by_student(student_id)
    return render_template('teacher/student_detail.html', student=student,
                           results=results, total_tests=total_tests, avg_score=avg_score)


# ---------- Results ----------

@teacher_bp.route('/results')
def view_results():
    denied = _teacher_required()
    if denied:
        return denied
    tests = Tests.find_by_teacher(session['user_id'])
    test_id = request.args.get('test_id')
    results = []
    chart_data = {}
    if test_id:
        results = Results.find_by_test(test_id)
        if results:
            chart_data = {
                'labels': [r['student'].username if r.get('student') else 'Unknown' for r in results],
                'scores': [round(float(r.get('percentage', 0)), 2) for r in results],
            }
    return render_template('teacher/view_results.html', tests=tests,
                           selected_test_id=test_id, results=results, chart_data=chart_data)


# ---------- Dynamic Question Generator ----------

@teacher_bp.route('/dynamic_generator', methods=['GET', 'POST'])
def dynamic_generator():
    denied = _teacher_required()
    if denied:
        return denied

    uid = session['user_id']
    cfg = current_app.config
    available_topics = [t for t in Questions.distinct_field('topic', uid) if t]

    providers = get_provider_status(cfg.get('OPENAI_API_KEY', ''), cfg.get('GEMINI_API_KEY', ''))

    if request.method == 'POST':
        topic = request.form.get('topic')
        num_questions = int(request.form.get('num_questions', 5))
        difficulty = request.form.get('difficulty', 'Medium')
        bl_level = request.form.get('bl_level', 'Apply')
        question_type = request.form.get('question_type', 'mcq')
        engineering_level = request.form.get('engineering_level', 'Intermediate')

        try:
            similarity_threshold = float(request.form.get('similarity_threshold', 0.85))
        except (ValueError, TypeError):
            similarity_threshold = 0.85

        if not topic or topic == 'All':
            flash('Please select a specific topic/folder to generate questions from', 'error')
            return redirect(url_for('teacher.dynamic_generator'))

        sample_questions = Questions.find_by_creator(uid, topic=topic, limit=10)
        if not sample_questions:
            flash('No questions found in the selected topic. Please upload questions first.', 'error')
            return redirect(url_for('teacher.dynamic_generator'))

        try:
            result = generate_questions(
                sample_questions=sample_questions,
                num_questions=num_questions,
                difficulty=difficulty,
                bl_level=bl_level,
                engineering_level=engineering_level,
                openai_api_key=cfg.get('OPENAI_API_KEY', ''),
                openai_model=cfg.get('OPENAI_MODEL_NAME', 'gpt-4o-mini'),
                gemini_api_key=cfg.get('GEMINI_API_KEY', ''),
                gemini_model=cfg.get('GEMINI_MODEL_NAME', 'gemini-2.0-flash'),
                similarity_threshold=similarity_threshold,
                question_type=question_type,
            )

            generated = result['questions']
            provider = result['provider']
            gen_error = result.get('error')

            if not generated:
                msg = 'Failed to generate questions.'
                if gen_error:
                    msg += f' ({gen_error})'
                flash(msg, 'error')
                return redirect(url_for('teacher.dynamic_generator'))

            # Save to DB
            added = 0
            for q_data in generated:
                if Questions.find_one_by_text(q_data.get('question_text', ''), uid):
                    continue
                doc = {
                    'question_text': q_data.get('question_text', ''),
                    'question_type': q_data.get('question_type', question_type),
                    'option_a': q_data.get('option_a', ''),
                    'option_b': q_data.get('option_b', ''),
                    'option_c': q_data.get('option_c', ''),
                    'option_d': q_data.get('option_d', ''),
                    'correct_answer': q_data.get('correct_answer', ''),
                    'bl_level': q_data.get('bl_level', bl_level),
                    'topic': topic,
                    'difficulty': q_data.get('difficulty', difficulty),
                    'creator_id': uid,
                }
                # Store type-specific fields
                for extra in ('blank_answer', 'match_left_items', 'match_right_items',
                              'match_correct_pairs', 'short_answer_text'):
                    if extra in q_data:
                        doc[extra] = q_data[extra]
                Questions.insert(doc)
                added += 1

            if added > 0:
                flash(f'Generated {added} new questions via {provider} and added to "{topic}"!', 'success')
            else:
                flash('Questions were generated but all already existed.', 'info')

        except Exception as e:
            print(f"[ERROR] Dynamic generator: {e}")
            import traceback
            traceback.print_exc()
            flash(f'Error generating questions: {e}', 'error')

        return redirect(url_for('teacher.dynamic_generator'))

    return render_template(
        'teacher/dynamic_generator.html',
        available_topics=sorted(available_topics),
        gemini_available=providers['gemini'],
        openai_available=providers['openai'],
        hf_available=providers['hf'],
    )


# ---------- CSV Exports ----------

@teacher_bp.route('/dynamic_generator/export/<topic>')
def export_questions_csv(topic):
    denied = _teacher_required()
    if denied:
        return denied
    questions = Questions.find_by_creator(session['user_id'], topic=topic)
    if not questions:
        flash(f'No questions found in topic "{topic}"', 'error')
        return redirect(url_for('teacher.dynamic_generator'))

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['Question', 'Type', 'Option A', 'Option B', 'Option C', 'Option D',
                      'Answer', 'BL Level', 'Topic', 'Difficulty',
                      'Blank Answer', 'Match Left', 'Match Right', 'Model Answer'])
    for q in questions:
        import json as _json
        writer.writerow([
            q.get('question_text'), q.get('question_type', 'mcq'),
            q.get('option_a', ''), q.get('option_b', ''),
            q.get('option_c', ''), q.get('option_d', ''),
            q.get('correct_answer', ''),
            q.get('bl_level'), q.get('topic'), q.get('difficulty', 'Medium'),
            q.get('blank_answer', ''),
            _json.dumps(q.get('match_left_items', [])) if q.get('match_left_items') else '',
            _json.dumps(q.get('match_right_items', [])) if q.get('match_right_items') else '',
            q.get('short_answer_text', ''),
        ])
    output.seek(0)
    mem = io.BytesIO()
    mem.write(output.getvalue().encode('utf-8'))
    mem.seek(0)
    output.close()
    safe_topic = re.sub(r'[^\w\s-]', '', topic).strip().replace(' ', '_')
    filename = f'questions_{safe_topic}_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv'
    return send_file(mem, mimetype='text/csv', as_attachment=True, download_name=filename)


@teacher_bp.route('/dynamic_generator/export_recent')
def export_recent_generated_csv():
    denied = _teacher_required()
    if denied:
        return denied
    cutoff = datetime.utcnow() - timedelta(hours=24)
    questions = Questions.find_recent(session['user_id'], cutoff)
    if not questions:
        flash('No recently generated questions found (last 24 hours)', 'error')
        return redirect(url_for('teacher.dynamic_generator'))

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['Question', 'Type', 'Option A', 'Option B', 'Option C', 'Option D',
                      'Answer', 'BL Level', 'Topic', 'Difficulty',
                      'Blank Answer', 'Match Left', 'Match Right', 'Model Answer'])
    for q in questions:
        import json as _json
        writer.writerow([
            q.get('question_text'), q.get('question_type', 'mcq'),
            q.get('option_a', ''), q.get('option_b', ''),
            q.get('option_c', ''), q.get('option_d', ''),
            q.get('correct_answer', ''),
            q.get('bl_level'), q.get('topic'), q.get('difficulty', 'Medium'),
            q.get('blank_answer', ''),
            _json.dumps(q.get('match_left_items', [])) if q.get('match_left_items') else '',
            _json.dumps(q.get('match_right_items', [])) if q.get('match_right_items') else '',
            q.get('short_answer_text', ''),
        ])
    output.seek(0)
    mem = io.BytesIO()
    mem.write(output.getvalue().encode('utf-8'))
    mem.seek(0)
    output.close()
    filename = f'recent_questions_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv'
    return send_file(mem, mimetype='text/csv', as_attachment=True, download_name=filename)
