from flask import Flask, render_template, request, redirect, url_for, flash, session
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from datetime import datetime
import os
import json
import re
import random

from database import db, User, Question, Test, TestQuestion, Assignment, Answer, Result
from nlp_processor import NLPProcessor

# Configure Gemini API
try:
    import google.generativeai as genai
    genai.configure(api_key=os.getenv('GEMINI_API_KEY', 'your-gemini-api-key-here'))
    GEMINI_AVAILABLE = True
except ImportError:
    GEMINI_AVAILABLE = False


app = Flask(__name__)
app.config['SECRET_KEY'] = 'dqg-secret-key-2024'
# Create instance directory first
import pathlib
BASE_DIR = pathlib.Path(__file__).resolve().parent
INSTANCE_DIR = BASE_DIR / 'instance'
INSTANCE_DIR.mkdir(exist_ok=True)
app.config['SQLALCHEMY_DATABASE_URI'] = f'sqlite:///{INSTANCE_DIR / "dqg.db"}'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024

ALLOWED_EXTENSIONS = {'csv', 'pdf'}


def allowed_file(filename: str) -> bool:
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


db.init_app(app)


@app.route('/')
def index():
    return render_template('index.html')

@app.route('/landing')
def landing():
    return render_template('index.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        user = User.query.filter_by(username=username).first()
        if user and check_password_hash(user.password, password):
            session['user_id'] = user.id
            session['username'] = user.username
            session['role'] = user.role
            return redirect(url_for('teacher_dashboard' if user.role == 'teacher' else 'student_dashboard'))
        flash('Invalid credentials', 'error')
    return render_template('login.html')


@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        role = request.form.get('role')
        if User.query.filter_by(username=username).first():
            flash('Username already exists', 'error')
            return redirect(url_for('register'))
        if User.query.filter_by(email=email).first():
            flash('Email already exists', 'error')
            return redirect(url_for('register'))
        user = User(username=username, email=email, password=generate_password_hash(password), role=role)
        db.session.add(user)
        db.session.commit()
        flash('Registration successful! Please login.', 'success')
        return redirect(url_for('login'))
    return render_template('register.html')


@app.route('/logout')
def logout():
    session.clear()
    flash('Logged out successfully', 'success')
    return redirect(url_for('landing'))


@app.route('/teacher/dashboard')
def teacher_dashboard():
    if 'user_id' not in session or session.get('role') != 'teacher':
        flash('Access denied', 'error')
        return redirect(url_for('login'))
    tests = Test.query.filter_by(teacher_id=session['user_id']).order_by(Test.created_at.desc()).all()
    total_questions = Question.query.filter_by(creator_id=session['user_id']).count()
    total_students = User.query.filter_by(role='student').count()
    recent_results = Result.query.join(Test).filter(Test.teacher_id == session['user_id']).order_by(Result.completed_at.desc()).limit(10).all()
    
    # Chart data parameter preparation
    from collections import defaultdict
    from datetime import datetime, timedelta
    
    # Question distribution by topic (pie chart)
    questions = Question.query.filter_by(creator_id=session['user_id']).all()
    topic_dist = defaultdict(int)
    for q in questions:
        topic = q.topic or 'General'
        topic_dist[topic] += 1
    
    # Question distribution by BL level (donut chart)
    bl_dist = defaultdict(int)
    for q in questions:
        bl_dist[q.bl_level] += 1
    
    # Difficulty distribution
    difficulty_dist = defaultdict(int)
    for q in questions:
        diff = q.difficulty or 'Medium'
        difficulty_dist[diff] += 1
    
    # Performance over time (line chart - last 7 days)
    results = Result.query.join(Test).filter(Test.teacher_id == session['user_id']).order_by(Result.completed_at.asc()).all()
    performance_data = defaultdict(list)
    for i in range(7):
        date = (datetime.utcnow() - timedelta(days=6-i)).date()
        day_results = [r for r in results if r.completed_at and r.completed_at.date() == date]
        if day_results:
            avg_score = sum(r.percentage for r in day_results) / len(day_results)
            performance_data['dates'].append(date.strftime('%m/%d'))
            performance_data['scores'].append(round(avg_score, 1))
        else:
            performance_data['dates'].append(date.strftime('%m/%d'))
            performance_data['scores'].append(0)
    
    return render_template('teacher/dashboard.html', tests=tests, total_questions=total_questions, total_students=total_students, recent_results=recent_results, topic_dist=dict(topic_dist), bl_dist=dict(bl_dist), difficulty_dist=dict(difficulty_dist), performance_data=dict(performance_data))


@app.route('/teacher/upload', methods=['GET', 'POST'])
def upload_questions():
    if 'user_id' not in session or session.get('role') != 'teacher':
        flash('Access denied', 'error')
        return redirect(url_for('login'))
    if request.method == 'POST':
        file = request.files.get('file')
        folder_name = request.form.get('folder_name', '').strip()
        
        if not file or file.filename == '':
            flash('No file selected', 'error')
            return redirect(request.url)
        if not folder_name:
            flash('Please provide a folder/category name', 'error')
            return redirect(request.url)
        if not allowed_file(file.filename):
            flash('Invalid file type. Upload CSV or PDF.', 'error')
            return redirect(request.url)
        
        # Check if folder already exists and create subfolder if needed
        existing_topics = [row[0] for row in db.session.query(Question.topic).filter(
            Question.creator_id == session['user_id'],
            Question.topic.like(f'{folder_name}%')
        ).distinct().all()]
        
        final_folder = folder_name
        if existing_topics:
            # Check if main folder exists
            main_folder_exists = folder_name in existing_topics
            # Find the highest subfolder number
            subfolder_numbers = []
            for topic in existing_topics:
                if topic == folder_name:
                    continue
                if topic.startswith(f'{folder_name}/'):
                    try:
                        subfolder_name = topic.replace(f'{folder_name}/', '')
                        # Check if it's a numbered subfolder
                        if subfolder_name.isdigit():
                            subfolder_numbers.append(int(subfolder_name))
                    except:
                        pass
            if subfolder_numbers:
                next_number = max(subfolder_numbers) + 1
                final_folder = f'{folder_name}/{next_number}'
            elif main_folder_exists:
                final_folder = f'{folder_name}/1'
        
        filename = secure_filename(file.filename)
        file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
        file.save(file_path)
        processor = NLPProcessor()
        if filename.lower().endswith('.csv'):
            questions_data = processor.process_csv(file_path)
        else:
            questions_data = processor.process_pdf(file_path)
        added = 0
        for q in questions_data:
            exists = Question.query.filter_by(question_text=q['question_text'], creator_id=session['user_id']).first()
            if exists:
                continue
            question = Question(
                question_text=q['question_text'],
                option_a=q.get('option_a', ''),
                option_b=q.get('option_b', ''),
                option_c=q.get('option_c', ''),
                option_d=q.get('option_d', ''),
                correct_answer=q.get('correct_answer', 'A')[:1].upper(),
                bl_level=q.get('bl_level', 'Remember'),
                topic=final_folder,  # Use the folder name as topic
                difficulty=q.get('difficulty', 'Medium'),
                creator_id=session['user_id']
            )
            db.session.add(question)
            added += 1
        db.session.commit()
        try:
            os.remove(file_path)
        except Exception:
            pass
        if final_folder != folder_name:
            flash(f'Successfully uploaded {added} questions to folder "{final_folder}" (subfolder created)!', 'success')
        else:
            flash(f'Successfully uploaded {added} questions to folder "{final_folder}"!', 'success')
        return redirect(url_for('upload_questions'))
    questions = Question.query.filter_by(creator_id=session['user_id']).order_by(Question.created_at.desc()).all()
    return render_template('teacher/upload_questions.html', questions=questions)


@app.route('/teacher/create_test', methods=['GET', 'POST'])
def create_test():
    if 'user_id' not in session or session.get('role') != 'teacher':
        flash('Access denied', 'error')
        return redirect(url_for('login'))
    
    # Get available topics/folders from teacher's questions
    available_topics = [row[0] for row in db.session.query(Question.topic).filter(
        Question.creator_id == session['user_id'],
        Question.topic.isnot(None)
    ).distinct().order_by(Question.topic).all() if row[0]]
    
    # Get available BL levels
    available_bl_levels = [row[0] for row in db.session.query(Question.bl_level).filter(
        Question.creator_id == session['user_id']
    ).distinct().order_by(Question.bl_level).all() if row[0]]
    
    # Get available difficulties
    available_difficulties = [row[0] for row in db.session.query(Question.difficulty).filter(
        Question.creator_id == session['user_id'],
        Question.difficulty.isnot(None)
    ).distinct().order_by(Question.difficulty).all() if row[0]]
    
    if request.method == 'POST':
        title = request.form.get('title')
        description = request.form.get('description')
        num_questions = int(request.form.get('num_questions', 10))
        bl_level = request.form.get('bl_level', 'All')
        difficulty = request.form.get('difficulty', 'All')
        topic = request.form.get('topic', 'All')

        new_test = Test(title=title, description=description, teacher_id=session['user_id'])
        try:
            new_test.num_questions = num_questions
        except Exception:
            pass
        db.session.add(new_test)
        db.session.commit()

        # Build a pool of questions using filters (pool may be larger than num_questions)
        q_query = Question.query.filter_by(creator_id=session['user_id'])
        if bl_level != 'All':
            q_query = q_query.filter(Question.bl_level == bl_level)
        if difficulty != 'All':
            q_query = q_query.filter(Question.difficulty == difficulty)
        if topic != 'All':
            q_query = q_query.filter(Question.topic == topic)
        pool = q_query.all()

        # Add all filtered questions to pool for this test
        for idx, q in enumerate(pool, start=1):
            db.session.add(TestQuestion(test_id=new_test.id, question_id=q.id, question_number=idx))
        db.session.commit()

        flash('Test created successfully!', 'success')
        return redirect(url_for('assign_test', test_id=new_test.id))
    return render_template('teacher/create_test.html', 
                         available_topics=available_topics,
                         available_bl_levels=available_bl_levels,
                         available_difficulties=available_difficulties)


@app.route('/teacher/assign/<int:test_id>', methods=['GET', 'POST'])
def assign_test(test_id: int):
    if 'user_id' not in session or session.get('role') != 'teacher':
        flash('Access denied', 'error')
        return redirect(url_for('login'))
    test = Test.query.get_or_404(test_id)
    if test.teacher_id != session['user_id']:
        flash('Access denied', 'error')
        return redirect(url_for('teacher_dashboard'))
    if request.method == 'POST':
        # Optionally allow updating number of questions for this test
        try:
            num_q = request.form.get('num_questions', type=int)
            if num_q and num_q > 0:
                test.num_questions = num_q
                db.session.add(test)
        except Exception:
            pass

        student_ids = request.form.getlist('student_ids')
        for sid in student_ids:
            exists = Assignment.query.filter_by(test_id=test_id, student_id=int(sid)).first()
            if not exists:
                db.session.add(Assignment(test_id=test_id, student_id=int(sid), due_date=datetime.utcnow()))
        db.session.commit()
        flash('Test assigned successfully!', 'success')
        return redirect(url_for('teacher_dashboard'))
    students = User.query.filter_by(role='student').all()
    assigned_ids = [a.student_id for a in Assignment.query.filter_by(test_id=test_id).all()]
    return render_template('teacher/assign_test.html', test=test, students=students, assigned_student_ids=assigned_ids)


@app.route('/teacher/assignments')
def teacher_assignments():
    if 'user_id' not in session or session.get('role') != 'teacher':
        flash('Access denied', 'error')
        return redirect(url_for('login'))
    tests = Test.query.filter_by(teacher_id=session['user_id']).order_by(Test.created_at.desc()).all()
    # Precompute assigned counts
    test_id_to_assigned = {
        t.id: Assignment.query.filter_by(test_id=t.id).count() for t in tests
    }
    return render_template('teacher/assignments.html', tests=tests, assigned_counts=test_id_to_assigned)


@app.route('/teacher/monitor')
def teacher_monitor():
    if 'user_id' not in session or session.get('role') != 'teacher':
        flash('Access denied', 'error')
        return redirect(url_for('login'))

    # Tests owned by teacher for filter dropdown
    tests = Test.query.filter_by(teacher_id=session['user_id']).order_by(Test.created_at.desc()).all()
    test_id = request.args.get('test_id', type=int)
    return render_template('teacher/monitor.html', tests=tests, selected_test_id=test_id)


@app.route('/teacher/monitor_data')
def teacher_monitor_data():
    if 'user_id' not in session or session.get('role') != 'teacher':
        return jsonify({'error': 'unauthorized'}), 403
    teacher_id = session['user_id']
    test_id = request.args.get('test_id', type=int)

    # Limit to teacher's tests
    q_assign = Assignment.query.join(Test, Assignment.test_id == Test.id).filter(Test.teacher_id == teacher_id)
    if test_id:
        q_assign = q_assign.filter(Assignment.test_id == test_id)
    assignments = q_assign.all()

    data = {
        'not_started': [],
        'in_progress': [],
        'completed': []
    }

    # Build map of results and answers per assignment for quick checks
    assignment_ids = [a.id for a in assignments]
    answers_by_assignment = {aid: 0 for aid in assignment_ids}
    if assignment_ids:
        for row in Answer.query.with_entities(Answer.assignment_id, db.func.count(Answer.id)).filter(Answer.assignment_id.in_(assignment_ids)).group_by(Answer.assignment_id).all():
            answers_by_assignment[row[0]] = row[1]
    results_by_assignment = {r.assignment_id: r for r in Result.query.filter(Result.assignment_id.in_(assignment_ids)).all()}

    for a in assignments:
        student = User.query.get(a.student_id)
        status_obj = {
            'student': student.username,
            'email': student.email,
            'assignment_id': a.id,
            'test_id': a.test_id,
            'due_date': a.due_date.isoformat() if a.due_date else None,
        }
        if a.is_completed or a.id in results_by_assignment:
            res = results_by_assignment.get(a.id)
            status_obj['score'] = res.percentage if res else None
            data['completed'].append(status_obj)
        else:
            if answers_by_assignment.get(a.id, 0) > 0:
                data['in_progress'].append(status_obj)
            else:
                data['not_started'].append(status_obj)

    # Leaderboard: top students by avg percentage across teacher's tests
    leaderboard = []
    res_q = Result.query.join(Test, Result.test_id == Test.id).filter(Test.teacher_id == teacher_id)
    # Aggregate per student
    for student_id, avg_pct, cnt in db.session.query(Result.student_id, db.func.avg(Result.percentage), db.func.count(Result.id))\
            .join(Test, Result.test_id == Test.id)\
            .filter(Test.teacher_id == teacher_id)\
            .group_by(Result.student_id)\
            .order_by(db.func.avg(Result.percentage).desc())\
            .limit(10).all():
        stu = User.query.get(student_id)
        leaderboard.append({
            'student': stu.username if stu else str(student_id),
            'email': stu.email if stu else '',
            'avg': round(float(avg_pct or 0.0), 1),
            'attempts': int(cnt or 0)
        })

    return jsonify({
        'status': data,
        'leaderboard': leaderboard
    })


@app.route('/teacher/students')
def teacher_students():
    if 'user_id' not in session or session.get('role') != 'teacher':
        flash('Access denied', 'error')
        return redirect(url_for('login'))

    students = User.query.filter_by(role='student').order_by(User.created_at.desc()).all()
    total = len(students)
    return render_template('teacher/students.html', students=students, total=total)


@app.route('/teacher/results')
def view_results():
    if 'user_id' not in session or session.get('role') != 'teacher':
        flash('Access denied', 'error')
        return redirect(url_for('login'))
    tests = Test.query.filter_by(teacher_id=session['user_id']).all()
    test_id = request.args.get('test_id', type=int)
    results = []
    chart_data = {}
    if test_id:
        results = Result.query.filter_by(test_id=test_id).all()
        if results:
            chart_data = {
                'labels': [r.student.username for r in results],
                'scores': [r.percentage for r in results]
            }
    return render_template('teacher/view_results.html', tests=tests, selected_test_id=test_id, results=results, chart_data=chart_data)


@app.route('/teacher/dynamic_generator', methods=['GET', 'POST'])
def dynamic_generator():
    if 'user_id' not in session or session.get('role') != 'teacher':
        flash('Access denied', 'error')
        return redirect(url_for('login'))
    
    # Get available topics/folders from teacher's questions
    available_topics = [row[0] for row in db.session.query(Question.topic).filter(
        Question.creator_id == session['user_id'],
        Question.topic.isnot(None)
    ).distinct().order_by(Question.topic).all() if row[0]]
    
    if request.method == 'POST':
        topic = request.form.get('topic')
        num_questions = int(request.form.get('num_questions', 5))
        difficulty = request.form.get('difficulty', 'Medium')
        bl_level = request.form.get('bl_level', 'Apply')
        engineering_level = request.form.get('engineering_level', 'Intermediate')
        
        if not topic or topic == 'All':
            flash('Please select a specific topic/folder to generate questions from', 'error')
            return redirect(url_for('dynamic_generator'))
        
        # Get sample questions from the selected topic
        sample_questions = Question.query.filter(
            Question.creator_id == session['user_id'],
            Question.topic == topic
        ).limit(10).all()
        
        if not sample_questions:
            flash('No questions found in the selected topic. Please upload questions first.', 'error')
            return redirect(url_for('dynamic_generator'))
        
        if not GEMINI_AVAILABLE:
            flash('Gemini API is not available. Please install google-generativeai package.', 'error')
            return redirect(url_for('dynamic_generator'))
        
        try:
            # Generate questions using Gemini
            generated_questions = generate_questions_with_gemini(
                sample_questions, num_questions, difficulty, bl_level, engineering_level
            )
            
            # Save generated questions to database
            added_count = 0
            for q_data in generated_questions:
                # Check if question already exists
                exists = Question.query.filter_by(
                    question_text=q_data['question_text'], 
                    creator_id=session['user_id']
                ).first()
                if not exists:
                    question = Question(
                        question_text=q_data['question_text'],
                        option_a=q_data['option_a'],
                        option_b=q_data['option_b'],
                        option_c=q_data['option_c'],
                        option_d=q_data['option_d'],
                        correct_answer=q_data['correct_answer'],
                        bl_level=q_data['bl_level'],
                        topic=topic,  # Use the same topic as source
                        difficulty=q_data['difficulty'],
                        creator_id=session['user_id']
                    )
                    db.session.add(question)
                    added_count += 1
            
            db.session.commit()
            flash(f'Successfully generated and added {added_count} new questions to "{topic}"!', 'success')
            return redirect(url_for('dynamic_generator'))
            
        except Exception as e:
            flash(f'Error generating questions: {str(e)}', 'error')
            return redirect(url_for('dynamic_generator'))
    
    return render_template('teacher/dynamic_generator.html', 
                         available_topics=available_topics,
                         gemini_available=GEMINI_AVAILABLE)


def generate_questions_with_gemini(sample_questions, num_questions, difficulty, bl_level, engineering_level):
    """Generate new questions using Gemini AI based on sample questions"""
    
    # Prepare context from sample questions
    context = "Sample questions from the topic:\n\n"
    for i, q in enumerate(sample_questions[:5], 1):  # Use first 5 as context
        context += f"{i}. {q.question_text}\n"
        context += f"   A) {q.option_a}\n"
        context += f"   B) {q.option_b}\n"
        context += f"   C) {q.option_c}\n"
        context += f"   D) {q.option_d}\n"
        context += f"   Answer: {q.correct_answer}\n"
        context += f"   BL Level: {q.bl_level}\n"
        context += f"   Difficulty: {q.difficulty}\n\n"
    
    prompt = f"""
    You are an expert in creating educational MCQ questions for engineering students.
    
    Based on the following sample questions, generate {num_questions} new questions that:
    1. Follow the same topic and style as the samples
    2. Are at {engineering_level} engineering level
    3. Have {difficulty} difficulty
    4. Target {bl_level} Bloom's Taxonomy level
    5. Include realistic scenarios and practical applications
    
    Sample questions context:
    {context}
    
    Generate exactly {num_questions} questions in this JSON format:
    [
        {{
            "question_text": "Question here with engineering context",
            "option_a": "Option A",
            "option_b": "Option B", 
            "option_c": "Option C",
            "option_d": "Option D",
            "correct_answer": "A",
            "bl_level": "{bl_level}",
            "difficulty": "{difficulty}"
        }}
    ]
    
    Requirements:
    - Questions should be practical and scenario-based
    - Options should be plausible but only one correct
    - Use engineering terminology appropriately
    - Make questions challenging but fair
    - Include real-world applications when possible
    """
    
    try:
        model = genai.GenerativeModel('gemini-1.5-flash')
        response = model.generate_content(prompt)
        
        # Extract JSON from response
        content = response.text
        json_match = re.search(r'\[.*\]', content, re.DOTALL)
        
        if json_match:
            json_str = json_match.group(0)
            questions_data = json.loads(json_str)
            
            # Validate and clean the data
            validated_questions = []
            for q in questions_data:
                if all(key in q for key in ['question_text', 'option_a', 'option_b', 'option_c', 'option_d', 'correct_answer']):
                    validated_questions.append({
                        'question_text': q['question_text'].strip(),
                        'option_a': q['option_a'].strip(),
                        'option_b': q['option_b'].strip(),
                        'option_c': q['option_c'].strip(),
                        'option_d': q['option_d'].strip(),
                        'correct_answer': q['correct_answer'].strip().upper()[:1],
                        'bl_level': q.get('bl_level', bl_level),
                        'difficulty': q.get('difficulty', difficulty)
                    })
            
            return validated_questions
        else:
            raise Exception("Could not parse JSON from Gemini response")
            
    except Exception as e:
        raise Exception(f"Gemini API error: {str(e)}")


@app.route('/student/dashboard')
def student_dashboard():
    if 'user_id' not in session or session.get('role') != 'student':
        flash('Access denied', 'error')
        return redirect(url_for('login'))
    from collections import defaultdict
    from datetime import datetime, timedelta

    # KPIs
    total_assigned = Assignment.query.filter_by(student_id=session['user_id'], is_completed=False).count()
    total_completed = Result.query.filter_by(student_id=session['user_id']).count()
    avg_score_row = Result.query.with_entities(db.func.avg(Result.percentage)).filter_by(student_id=session['user_id']).first()
    avg_score = round((avg_score_row[0] or 0.0), 1)

    # Charts
    last_7 = [ (datetime.utcnow() - timedelta(days=6-i)).date() for i in range(7) ]
    daily_scores = []
    labels = []
    for d in last_7:
        day_results = Result.query.filter(Result.student_id==session['user_id'], db.func.date(Result.completed_at)==d.isoformat()).all()
        labels.append(d.strftime('%m/%d'))
        if day_results:
            daily_scores.append(round(sum(r.percentage for r in day_results)/len(day_results), 1))
        else:
            daily_scores.append(0)

    # Distribution by topic from attempted questions (fallback to all topics in bank if none)
    topic_dist = defaultdict(int)
    attempted = Answer.query.join(Question, Answer.question_id==Question.id).join(Assignment, Answer.assignment_id==Assignment.id).join(Result, Result.assignment_id==Assignment.id).filter(Result.student_id==session['user_id']).all()
    if attempted:
        for a in attempted:
            topic_dist[a.question.topic or 'General'] += 1
    else:
        for q in Question.query.limit(50).all():
            topic_dist[q.topic or 'General'] += 1

    results = Result.query.filter_by(student_id=session['user_id']).order_by(Result.completed_at.desc()).limit(10).all()
    return render_template('student/dashboard.html',
                           kpi_total_assigned=total_assigned,
                           kpi_total_completed=total_completed,
                           kpi_avg_score=avg_score,
                           results=results,
                           chart_line_labels=labels,
                           chart_line_scores=daily_scores,
                           chart_topic_labels=list(topic_dist.keys()),
                           chart_topic_values=list(topic_dist.values()))

@app.route('/student/ai_assistant')
def student_ai_assistant():
    if 'user_id' not in session or session.get('role') != 'student':
        flash('Access denied', 'error')
        return redirect(url_for('login'))

    student_id = session['user_id']

    answers = (
        Answer.query
        .join(Assignment, Answer.assignment_id == Assignment.id)
        .join(Question, Answer.question_id == Question.id)
        .filter(Assignment.student_id == student_id)
        .all()
    )

    topic_stats, bl_stats, difficulty_stats = {}, {}, {}

    def add_stat(bucket, key, is_correct):
        key = key or 'General'
        if key not in bucket:
            bucket[key] = {'attempts': 0, 'correct': 0}
        bucket[key]['attempts'] += 1
        bucket[key]['correct'] += 1 if is_correct else 0

    for a in answers:
        add_stat(topic_stats, getattr(a.question, 'topic', 'General'), a.is_correct)
        add_stat(bl_stats, getattr(a.question, 'bl_level', 'Remember'), a.is_correct)
        add_stat(difficulty_stats, getattr(a.question, 'difficulty', 'Medium'), a.is_correct)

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
    recommendations = []
    for wt in weak_topics:
        recommendations.append({
            'title': f"Revise: {wt['key']}",
            'detail': f"Accuracy {wt['accuracy']}% over {wt['attempts']} attempts. Focus practice on this topic.",
        })

    charts = {
        'topicAccuracy': {
            'labels': [t['key'] for t in topic_list],
            'values': [t['accuracy'] for t in topic_list],
        },
        'blAccuracy': {
            'labels': [b['key'] for b in bl_list],
            'values': [b['accuracy'] for b in bl_list],
        },
        'difficultyAccuracy': {
            'labels': [d['key'] for d in diff_list],
            'values': [d['accuracy'] for d in diff_list],
        },
    }

    total_attempts = sum(t['attempts'] for t in topic_list)
    total_correct = sum(t['correct'] for t in topic_list)
    overall_accuracy = round((total_correct / max(1, total_attempts)) * 100, 1)

    kpis = {
        'overall_accuracy': overall_accuracy,
        'total_attempts': total_attempts,
        'topics_mastered': len([t for t in topic_list if t['accuracy'] >= 80 and t['attempts'] >= 3]),
    }

    return render_template('student/ai_assistant.html',
                           kpis=kpis,
                           topic_list=topic_list,
                           bl_list=bl_list,
                           diff_list=diff_list,
                           recommendations=recommendations,
                           charts=charts)


@app.route('/student/ai_chat')
def student_ai_chat():
    if 'user_id' not in session or session.get('role') != 'student':
        flash('Access denied', 'error')
        return redirect(url_for('login'))
    return render_template('student/ai_chat.html')


@app.route('/ask_ai', methods=['POST'])
def ask_ai():
    if 'user_id' not in session:
        return jsonify({'error': 'unauthorized'}), 403
    data = request.get_json(silent=True) or {}
    prompt = (data.get('prompt') or '').strip()
    context = (data.get('context') or '').strip()
    if not prompt:
        return jsonify({'error': 'empty prompt'}), 400

    # Construct a helpful assistant prompt with optional context
    system = "You are a concise AI mentor for students. Explain clearly with simple examples."
    final_prompt = f"{system}\n\nQuestion: {prompt}\n\nContext (optional): {context}\n\nAnswer in 3-6 sentences."

    try:
        # Prefer Gemini if available (already configured elsewhere)
        from app import GEMINI_AVAILABLE  # type: ignore
    except Exception:
        GEMINI_AVAILABLE = False  # fallback if import fails

    try:
        if GEMINI_AVAILABLE:
            import google.generativeai as genai  # local import
            model = genai.GenerativeModel('gemini-1.5-flash')
            resp = model.generate_content(final_prompt)
            text = (getattr(resp, 'text', '') or '').strip()
            if not text:
                text = 'I could not generate an answer right now.'
            return jsonify({ 'answer': text })
        else:
            # Lightweight fallback response
            fallback = "This is a study assistant. Please provide more details or try again later."
            return jsonify({ 'answer': fallback })
    except Exception as e:
        return jsonify({ 'answer': f"Sorry, I ran into an issue: {str(e)}" })


def _summarize_points(text: str, max_words: int = 60) -> str:
    """Summarize text into short notes. Tries transformers, then Gemini, else fallback."""
    summary = None
    # 1) Try transformers (optional dependency)
    try:
        from transformers import pipeline  # type: ignore
        summarizer = pipeline('summarization', model='sshleifer/distilbart-cnn-12-6')
        tgt = max(20, min(120, max_words))
        out = summarizer(text, max_length=tgt, min_length=15, do_sample=False)
        if out and isinstance(out, list) and out[0].get('summary_text'):
            summary = out[0]['summary_text']
    except Exception:
        pass
    # 2) Try Gemini
    if summary is None:
        try:
            from app import GEMINI_AVAILABLE  # type: ignore
        except Exception:
            GEMINI_AVAILABLE = False
        if GEMINI_AVAILABLE:
            try:
                import google.generativeai as genai
                prompt = (
                    "Summarize the key idea in 2-3 short bullet points for revision.\n\n" + text
                )
                model = genai.GenerativeModel('gemini-1.5-flash')
                resp = model.generate_content(prompt)
                summary = (getattr(resp, 'text', '') or '').strip()
            except Exception:
                summary = None
    # 3) Fallback
    if not summary:
        # crude fallback: take first sentence(s)
        summary = 'Key points: ' + (text[:220] + ('...' if len(text) > 220 else ''))
    return summary


@app.route('/student/revision')
def student_revision():
    if 'user_id' not in session or session.get('role') != 'student':
        flash('Access denied', 'error')
        return redirect(url_for('login'))

    student_id = session['user_id']
    # Get incorrect answered questions (most recent first), dedupe by question
    incorrect = (
        Answer.query
        .join(Question, Answer.question_id == Question.id)
        .join(Assignment, Answer.assignment_id == Assignment.id)
        .filter(Assignment.student_id == student_id, Answer.is_correct == False)
        .order_by(Answer.answered_at.desc())
        .all()
    )
    seen = set()
    cards = []
    for a in incorrect:
        if a.question_id in seen:
            continue
        seen.add(a.question_id)
        q = a.question
        core_text = f"Question: {q.question_text}\nYour answer was incorrect. Correct answer: {q.correct_answer}."
        summary = _summarize_points(core_text, max_words=60)
        cards.append({
            'question': q.question_text,
            'summary': summary,
            'correct': q.correct_answer,
            'topic': q.topic or 'General',
            'bl': q.bl_level or 'Remember',
            'difficulty': q.difficulty or 'Medium',
        })
        if len(cards) >= 30:
            break

    return render_template('student/revision.html', cards=cards)

@app.route('/student/assignments')
def student_assignments():
    if 'user_id' not in session or session.get('role') != 'student':
        flash('Access denied', 'error')
        return redirect(url_for('login'))
    assignments = Assignment.query.filter_by(student_id=session['user_id'], is_completed=False).all()
    return render_template('student/assignments.html', assignments=assignments)


@app.route('/student/test/<int:assignment_id>', methods=['GET', 'POST'])
def take_test(assignment_id: int):
    if 'user_id' not in session or session.get('role') != 'student':
        flash('Access denied', 'error')
        return redirect(url_for('login'))
    assignment = Assignment.query.get_or_404(assignment_id)
    if assignment.student_id != session['user_id']:
        flash('Access denied', 'error')
        return redirect(url_for('student_dashboard'))
    if assignment.is_completed:
        flash('Test already completed', 'error')
        return redirect(url_for('student_dashboard'))

    if request.method == 'POST':
        # Grade and save
        test_questions = TestQuestion.query.filter_by(test_id=assignment.test_id).all()
        test_obj = Test.query.get(assignment.test_id)
        # Get num_questions from test, default to 10, but never exceed available pool
        num_q = test_obj.num_questions if (hasattr(test_obj, 'num_questions') and test_obj.num_questions) else 10
        total_questions = min(int(num_q), len(test_questions))
        selected_ids = _select_questions_for_student(test_questions, assignment.student_id, total_questions)
        correct = 0
        for qid in selected_ids:
            q = Question.query.get(qid)
            ans = (request.form.get(f'question_{qid}', '') or '').upper()[:1]
            is_correct = (ans == (q.correct_answer or ''))
            if is_correct:
                correct += 1
            db.session.add(Answer(assignment_id=assignment.id, question_id=qid, student_answer=ans, is_correct=is_correct))
        percentage = (correct / total_questions * 100) if total_questions else 0.0
        db.session.add(Result(assignment_id=assignment.id, student_id=session['user_id'], test_id=assignment.test_id, score=correct, total_questions=total_questions, percentage=percentage, time_taken=None))
        assignment.is_completed = True
        assignment.completed_at = datetime.utcnow()
        db.session.commit()
        flash('Test submitted successfully!', 'success')
        # Redirect to latest result for this assignment
        res = Result.query.filter_by(assignment_id=assignment.id).order_by(Result.completed_at.desc()).first()
        return redirect(url_for('view_result', result_id=res.id))

    # GET: present randomized questions per student from pool
    test_questions = TestQuestion.query.filter_by(test_id=assignment.test_id).all()
    test_obj = Test.query.get(assignment.test_id)
    # Get num_questions from test, default to 10, but never exceed available pool
    num_q = test_obj.num_questions if (hasattr(test_obj, 'num_questions') and test_obj.num_questions) else 10
    total_questions = min(int(num_q), len(test_questions))
    selected_ids = _select_questions_for_student(test_questions, assignment.student_id, total_questions)
    questions = [Question.query.get(qid) for qid in selected_ids]
    return render_template('student/take_test.html', assignment=assignment, questions=questions)


def _select_questions_for_student(test_questions, student_id: int, k: int):
    import random
    pool_ids = [tq.question_id for tq in test_questions]
    random.Random(student_id + len(pool_ids)).shuffle(pool_ids)
    return pool_ids[:min(k, len(pool_ids))]


@app.route('/student/result/<int:result_id>')
def view_result(result_id: int):
    if 'user_id' not in session or session.get('role') != 'student':
        flash('Access denied', 'error')
        return redirect(url_for('login'))
    result = Result.query.get_or_404(result_id)
    if result.student_id != session['user_id']:
        flash('Access denied', 'error')
        return redirect(url_for('student_dashboard'))
    answers = Answer.query.filter_by(assignment_id=result.assignment_id).all()
    return render_template('student/results.html', result=result, answers=answers)


# Ensure directories exist
os.makedirs('instance', exist_ok=True)
os.makedirs('uploads', exist_ok=True)

with app.app_context():
    db.create_all()
    if not User.query.filter_by(username='admin').first():
        db.session.add(User(username='admin', email='admin@dqg.com', password=generate_password_hash('admin123'), role='teacher'))
        db.session.commit()


if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)

