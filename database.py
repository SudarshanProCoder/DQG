"""
MongoDB document models for DQG.

Each class wraps a PyMongo collection and provides ORM-like helpers.
Documents are plain dicts with an `_id` ObjectId.
"""

from datetime import datetime
from bson import ObjectId
from extensions import get_db


# ---------------------------------------------------------------------------
# Helper: make a dict attribute-accessible (so templates can use doc.field)
# ---------------------------------------------------------------------------

class Doc(dict):
    """A dict subclass that allows attribute access (doc.key) for Jinja templates."""

    def __getattr__(self, key):
        try:
            return self[key]
        except KeyError:
            raise AttributeError(f"No attribute '{key}'")

    def __setattr__(self, key, value):
        self[key] = value

    @property
    def id(self):
        """Return stringified _id for url_for and template use."""
        return str(self.get('_id', ''))


def _wrap(doc):
    """Wrap a raw MongoDB dict in Doc, or return None."""
    if doc is None:
        return None
    return Doc(doc)


def _wrap_many(cursor):
    """Wrap all documents from a cursor."""
    return [Doc(d) for d in cursor]


# ---------------------------------------------------------------------------
# Collection accessors
# ---------------------------------------------------------------------------

def users_col():
    return get_db()['users']

def questions_col():
    return get_db()['questions']

def tests_col():
    return get_db()['tests']

def assignments_col():
    return get_db()['assignments']

def answers_col():
    return get_db()['answers']

def results_col():
    return get_db()['results']


# ---------------------------------------------------------------------------
# User helpers
# ---------------------------------------------------------------------------

class Users:
    @staticmethod
    def find_by_id(user_id):
        if isinstance(user_id, str):
            user_id = ObjectId(user_id)
        return _wrap(users_col().find_one({'_id': user_id}))

    @staticmethod
    def find_by_username(username):
        return _wrap(users_col().find_one({'username': username}))

    @staticmethod
    def find_by_email(email):
        return _wrap(users_col().find_one({'email': email}))

    @staticmethod
    def find_by_role(role, sort=None):
        q = users_col().find({'role': role})
        if sort:
            q = q.sort(sort)
        return _wrap_many(q)

    @staticmethod
    def count_by_role(role):
        return users_col().count_documents({'role': role})

    @staticmethod
    def insert(data):
        data.setdefault('created_at', datetime.utcnow())
        result = users_col().insert_one(data)
        return str(result.inserted_id)

    @staticmethod
    def update(user_id, updates):
        if isinstance(user_id, str):
            user_id = ObjectId(user_id)
        users_col().update_one({'_id': user_id}, {'$set': updates})


# ---------------------------------------------------------------------------
# Question helpers
# ---------------------------------------------------------------------------

class Questions:
    @staticmethod
    def find_by_id(q_id):
        if isinstance(q_id, str):
            q_id = ObjectId(q_id)
        return _wrap(questions_col().find_one({'_id': q_id}))

    @staticmethod
    def find_by_ids(id_list):
        oids = [ObjectId(i) if isinstance(i, str) else i for i in id_list]
        return _wrap_many(questions_col().find({'_id': {'$in': oids}}))

    @staticmethod
    def find_by_creator(creator_id, topic=None, bl_level=None, difficulty=None,
                        question_type=None, sort=None, limit=0):
        filt = {'creator_id': str(creator_id)}
        if topic and topic != 'All':
            filt['topic'] = topic
        if bl_level and bl_level != 'All' and bl_level != ['All']:
            if isinstance(bl_level, list):
                # Filter out 'All' if it's in the list
                levels = [l for l in bl_level if l != 'All']
                if levels:
                    filt['bl_level'] = {'$in': levels}
            else:
                filt['bl_level'] = bl_level
        if difficulty and difficulty != 'All':
            filt['difficulty'] = difficulty
        if question_type and question_type != 'All':
            if isinstance(question_type, list):
                filt['question_type'] = {'$in': question_type}
            else:
                filt['question_type'] = question_type
        q = questions_col().find(filt)
        if sort:
            q = q.sort(sort)
        if limit:
            q = q.limit(limit)
        return _wrap_many(q)

    @staticmethod
    def count_by_creator(creator_id):
        return questions_col().count_documents({'creator_id': str(creator_id)})

    @staticmethod
    def distinct_field(field, creator_id):
        return questions_col().distinct(field, {'creator_id': str(creator_id)})

    @staticmethod
    def find_one_by_text(text, creator_id):
        return _wrap(questions_col().find_one({
            'question_text': text,
            'creator_id': str(creator_id),
        }))

    @staticmethod
    def find_recent(creator_id, since):
        return _wrap_many(questions_col().find({
            'creator_id': str(creator_id),
            'created_at': {'$gte': since},
        }).sort('created_at', -1))

    @staticmethod
    def find_by_topic_prefix(creator_id, prefix):
        import re
        pattern = re.compile(f'^{re.escape(prefix)}')
        return questions_col().distinct('topic', {
            'creator_id': str(creator_id),
            'topic': {'$regex': pattern},
        })

    @staticmethod
    def insert(data):
        data.setdefault('created_at', datetime.utcnow())
        data.setdefault('question_type', 'mcq')
        data['creator_id'] = str(data['creator_id'])
        result = questions_col().insert_one(data)
        return str(result.inserted_id)


# ---------------------------------------------------------------------------
# Test helpers
# ---------------------------------------------------------------------------

class Tests:
    @staticmethod
    def find_by_id(test_id):
        if isinstance(test_id, str):
            test_id = ObjectId(test_id)
        return _wrap(tests_col().find_one({'_id': test_id}))

    @staticmethod
    def find_by_teacher(teacher_id, sort=None):
        q = tests_col().find({'teacher_id': str(teacher_id)})
        if sort:
            q = q.sort(sort)
        return _wrap_many(q)

    @staticmethod
    def insert(data):
        data.setdefault('created_at', datetime.utcnow())
        data.setdefault('is_active', True)
        data.setdefault('question_ids', [])
        data['teacher_id'] = str(data['teacher_id'])
        result = tests_col().insert_one(data)
        return str(result.inserted_id)

    @staticmethod
    def update(test_id, updates):
        if isinstance(test_id, str):
            test_id = ObjectId(test_id)
        tests_col().update_one({'_id': test_id}, {'$set': updates})

    @staticmethod
    def delete(test_id):
        if isinstance(test_id, str):
            test_id = ObjectId(test_id)
        tid_str = str(test_id)
        # Cascade: delete assignments, answers, results
        assignment_ids = [a['_id'] for a in assignments_col().find({'test_id': tid_str}, {'_id': 1})]
        if assignment_ids:
            a_id_strs = [str(a) for a in assignment_ids]
            answers_col().delete_many({'assignment_id': {'$in': a_id_strs}})
            results_col().delete_many({'assignment_id': {'$in': a_id_strs}})
            assignments_col().delete_many({'test_id': tid_str})
        results_col().delete_many({'test_id': tid_str})
        tests_col().delete_one({'_id': test_id})


# ---------------------------------------------------------------------------
# Assignment helpers
# ---------------------------------------------------------------------------

class Assignments:
    @staticmethod
    def find_by_id(a_id):
        if isinstance(a_id, str):
            a_id = ObjectId(a_id)
        return _wrap(assignments_col().find_one({'_id': a_id}))

    @staticmethod
    def find_by_test(test_id):
        return _wrap_many(assignments_col().find({'test_id': str(test_id)}))

    @staticmethod
    def find_by_student(student_id, is_completed=None):
        filt = {'student_id': str(student_id)}
        if is_completed is not None:
            filt['is_completed'] = is_completed
        return _wrap_many(assignments_col().find(filt))

    @staticmethod
    def find_one(test_id, student_id, is_completed=None):
        filt = {
            'test_id': str(test_id),
            'student_id': str(student_id),
        }
        if is_completed is not None:
            filt['is_completed'] = is_completed
        return _wrap(assignments_col().find_one(filt))

    @staticmethod
    def count_by_test(test_id):
        return assignments_col().count_documents({'test_id': str(test_id)})

    @staticmethod
    def insert(data):
        data.setdefault('assigned_at', datetime.utcnow())
        data.setdefault('is_completed', False)
        data.setdefault('completed_at', None)
        data['test_id'] = str(data['test_id'])
        data['student_id'] = str(data['student_id'])
        result = assignments_col().insert_one(data)
        return str(result.inserted_id)

    @staticmethod
    def update(a_id, updates):
        if isinstance(a_id, str):
            a_id = ObjectId(a_id)
        assignments_col().update_one({'_id': a_id}, {'$set': updates})

    @staticmethod
    def find_by_tests_teacher(teacher_id, test_id=None):
        """Find assignments for tests belonging to a teacher."""
        test_filt = {'teacher_id': str(teacher_id)}
        if test_id:
            test_filt['_id'] = ObjectId(test_id)
        test_ids = [str(t['_id']) for t in tests_col().find(test_filt, {'_id': 1})]
        if not test_ids:
            return []
        return _wrap_many(assignments_col().find({'test_id': {'$in': test_ids}}))


# ---------------------------------------------------------------------------
# Answer helpers
# ---------------------------------------------------------------------------

class Answers:
    @staticmethod
    def find_by_assignment(assignment_id):
        return _wrap_many(answers_col().find({'assignment_id': str(assignment_id)}))

    @staticmethod
    def count_by_assignments(assignment_ids):
        """Return dict {assignment_id_str: count}."""
        pipeline = [
            {'$match': {'assignment_id': {'$in': [str(a) for a in assignment_ids]}}},
            {'$group': {'_id': '$assignment_id', 'count': {'$sum': 1}}},
        ]
        result = {}
        for doc in answers_col().aggregate(pipeline):
            result[doc['_id']] = doc['count']
        return result

    @staticmethod
    def find_by_student_with_questions(student_id):
        """Get answers for a student, with question data attached."""
        assignments = Assignments.find_by_student(str(student_id))
        a_ids = [a.id for a in assignments]
        if not a_ids:
            return []
        raw_answers = _wrap_many(answers_col().find({'assignment_id': {'$in': a_ids}}))
        # Attach question data
        q_ids = list(set(a['question_id'] for a in raw_answers))
        q_map = {}
        if q_ids:
            for q in Questions.find_by_ids(q_ids):
                q_map[q.id] = q
        for a in raw_answers:
            a['question'] = q_map.get(a['question_id'])
        return raw_answers

    @staticmethod
    def insert(data):
        data.setdefault('answered_at', datetime.utcnow())
        data['assignment_id'] = str(data['assignment_id'])
        data['question_id'] = str(data['question_id'])
        result = answers_col().insert_one(data)
        return str(result.inserted_id)


# ---------------------------------------------------------------------------
# Result helpers
# ---------------------------------------------------------------------------

class Results:
    @staticmethod
    def find_by_id(r_id):
        if isinstance(r_id, str):
            r_id = ObjectId(r_id)
        doc = _wrap(results_col().find_one({'_id': r_id}))
        if doc:
            # Attach student info
            doc['student'] = Users.find_by_id(doc.get('student_id', ''))
            doc['assignment'] = Assignments.find_by_id(doc.get('assignment_id', ''))
        return doc

    @staticmethod
    def find_by_student(student_id, sort=None, limit=0):
        q = results_col().find({'student_id': str(student_id)})
        if sort:
            q = q.sort(sort)
        if limit:
            q = q.limit(limit)
        docs = _wrap_many(q)
        # Attach student info
        student = Users.find_by_id(student_id)
        for d in docs:
            d['student'] = student
        return docs

    @staticmethod
    def find_by_test(test_id):
        docs = _wrap_many(results_col().find({'test_id': str(test_id)}))
        # Attach student info
        s_ids = list(set(d.get('student_id', '') for d in docs))
        s_map = {s.id: s for s in [Users.find_by_id(sid) for sid in s_ids] if s}
        for d in docs:
            d['student'] = s_map.get(d.get('student_id', ''))
        return docs

    @staticmethod
    def find_by_assignment(assignment_id):
        return _wrap(results_col().find_one({'assignment_id': str(assignment_id)}))

    @staticmethod
    def find_by_teacher(teacher_id, sort=None, limit=0):
        test_ids = [str(t['_id']) for t in tests_col().find({'teacher_id': str(teacher_id)}, {'_id': 1})]
        if not test_ids:
            return []
        q = results_col().find({'test_id': {'$in': test_ids}})
        if sort:
            q = q.sort(sort)
        if limit:
            q = q.limit(limit)
        return _wrap_many(q)

    @staticmethod
    def count_by_student(student_id):
        return results_col().count_documents({'student_id': str(student_id)})

    @staticmethod
    def avg_percentage_by_student(student_id):
        pipeline = [
            {'$match': {'student_id': str(student_id)}},
            {'$group': {'_id': None, 'avg': {'$avg': '$percentage'}}},
        ]
        result = list(results_col().aggregate(pipeline))
        return round(result[0]['avg'], 2) if result and result[0]['avg'] else 0.0

    @staticmethod
    def leaderboard(teacher_id, limit=10):
        test_ids = [str(t['_id']) for t in tests_col().find({'teacher_id': str(teacher_id)}, {'_id': 1})]
        if not test_ids:
            return []
        pipeline = [
            {'$match': {'test_id': {'$in': test_ids}}},
            {'$group': {
                '_id': '$student_id',
                'avg': {'$avg': '$percentage'},
                'count': {'$sum': 1},
            }},
            {'$sort': {'avg': -1}},
            {'$limit': limit},
        ]
        rows = []
        for doc in results_col().aggregate(pipeline):
            stu = Users.find_by_id(doc['_id'])
            rows.append({
                'student': stu.username if stu else str(doc['_id']),
                'email': stu.email if stu else '',
                'avg': round(doc['avg'] or 0, 2),
                'attempts': doc['count'],
            })
        return rows

    @staticmethod
    def insert(data):
        data.setdefault('completed_at', datetime.utcnow())
        data['student_id'] = str(data['student_id'])
        data['test_id'] = str(data['test_id'])
        data['assignment_id'] = str(data['assignment_id'])
        result = results_col().insert_one(data)
        return str(result.inserted_id)


# ---------------------------------------------------------------------------
# Index creation (called once at app startup)
# ---------------------------------------------------------------------------

def create_indexes():
    """Create MongoDB indexes for performance."""
    users_col().create_index('username', unique=True)
    users_col().create_index('email', unique=True)
    users_col().create_index('role')

    questions_col().create_index('creator_id')
    questions_col().create_index([('creator_id', 1), ('topic', 1)])
    questions_col().create_index([('question_text', 1), ('creator_id', 1)])

    tests_col().create_index('teacher_id')

    assignments_col().create_index('test_id')
    assignments_col().create_index('student_id')

    answers_col().create_index('assignment_id')
    answers_col().create_index('question_id')

    results_col().create_index('student_id')
    results_col().create_index('test_id')
    results_col().create_index('assignment_id')

    print("[INFO] MongoDB indexes created/verified")
