"""Batch-update all url_for references in templates."""
import os

REPLACEMENTS = {
    "url_for('teacher_dashboard')": "url_for('teacher.teacher_dashboard')",
    "url_for('upload_questions')": "url_for('teacher.upload_questions')",
    "url_for('create_test')": "url_for('teacher.create_test')",
    "url_for('teacher_assignments')": "url_for('teacher.teacher_assignments')",
    "url_for('assign_test'": "url_for('teacher.assign_test'",
    "url_for('dynamic_generator')": "url_for('teacher.dynamic_generator')",
    "url_for('teacher_monitor')": "url_for('teacher.teacher_monitor')",
    "url_for('teacher_students')": "url_for('teacher.teacher_students')",
    "url_for('view_results')": "url_for('teacher.view_results')",
    "url_for('create_question_paper')": "url_for('teacher.create_question_paper')",
    "url_for('export_recent_generated_csv')": "url_for('teacher.export_recent_generated_csv')",
    "url_for('export_questions_csv'": "url_for('teacher.export_questions_csv'",
    "url_for('delete_test'": "url_for('teacher.delete_test'",
    "url_for('teacher_view_student'": "url_for('teacher.teacher_view_student'",
    "url_for('teacher_monitor_data')": "url_for('teacher.teacher_monitor_data')",
    "url_for('student_dashboard')": "url_for('student.student_dashboard')",
    "url_for('student_assignments')": "url_for('student.student_assignments')",
    "url_for('student_profile')": "url_for('student.student_profile')",
    "url_for('student_ai_assistant')": "url_for('student.student_ai_assistant')",
    "url_for('student_ai_chat')": "url_for('student.student_ai_chat')",
    "url_for('student_revision')": "url_for('student.student_revision')",
    "url_for('view_result'": "url_for('student.view_result'",
    "url_for('take_test'": "url_for('student.take_test'",
}

template_dir = r"d:\DQG_Project\templates"
for root, dirs, files in os.walk(template_dir):
    for fname in files:
        if not fname.endswith(".html"):
            continue
        path = os.path.join(root, fname)
        with open(path, "r", encoding="utf-8") as f:
            content = f.read()
        original = content
        for old, new in REPLACEMENTS.items():
            content = content.replace(old, new)
        if content != original:
            with open(path, "w", encoding="utf-8") as f:
                f.write(content)
            print(f"Updated: {path}")

print("Done!")
