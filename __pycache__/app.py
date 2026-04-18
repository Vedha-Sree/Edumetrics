import json
from flask import (
    Flask, render_template, redirect, url_for, flash, request,
    abort, jsonify, send_file
)
from flask_sqlalchemy import SQLAlchemy
from flask_login import (
    LoginManager, UserMixin, login_user, login_required,
    logout_user, current_user
)
from flask_wtf import FlaskForm
from wtforms import (
    StringField, PasswordField, SubmitField,
    SelectField, TextAreaField
)
from wtforms.validators import DataRequired, Length
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from jinja2 import DictLoader
import io
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
import datetime

# Flask app setup
app = Flask(__name__)
app.config['SECRET_KEY'] = 'a_very_secret_key'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///site.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max upload size

db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'

# ----- Database Models -----
class User(db.Model, UserMixin):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(150), unique=True, nullable=False)
    password_hash = db.Column(db.String(150), nullable=False)
    role = db.Column(db.String(10), nullable=False)  # 'student' or 'teacher'

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class Test(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(150), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.datetime.utcnow)
    teacher_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    questions = db.relationship('Question', backref='test', lazy=True)


class Question(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    test_id = db.Column(db.Integer, db.ForeignKey('test.id'), nullable=False)
    content = db.Column(db.String(500), nullable=False)
    question_type = db.Column(db.String(20), nullable=False)  # 'mcq' or 'short'
    options_json = db.Column(db.Text)  # JSON encoded list of options for MCQ
    correct_answer = db.Column(db.String(150), nullable=True)  # correct answer for MCQ or model answer for short


class StudentTestAttempt(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    test_id = db.Column(db.Integer, db.ForeignKey('test.id'), nullable=False)
    score = db.Column(db.Integer, nullable=False)
    total = db.Column(db.Integer, nullable=False)
    submitted_at = db.Column(db.DateTime, default=datetime.datetime.utcnow)
    answers_json = db.Column(db.Text, nullable=False)  # JSON dict {question_id: answer_string}


# ----- Forms -----
class RegistrationForm(FlaskForm):
    username = StringField('Username', validators=[DataRequired(), Length(min=2, max=150)])
    password = PasswordField('Password', validators=[DataRequired()])
    role = SelectField('Role', choices=[('student', 'Student'), ('teacher', 'Teacher')], validators=[DataRequired()])
    submit = SubmitField('Register')


class LoginForm(FlaskForm):
    username = StringField('Username', validators=[DataRequired()])
    password = PasswordField('Password', validators=[DataRequired()])
    submit = SubmitField('Login')


class UploadTestForm(FlaskForm):
    title = StringField('Test Title', validators=[DataRequired(), Length(min=2, max=150)])
    submit = SubmitField('Create Test')


# Load user for flask-login
@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


# ----- Routes -----
@app.route("/")
def landing():
    return render_template("landing.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('teacher_dashboard') if current_user.role=='teacher' else url_for('student_dashboard'))
    form = RegistrationForm()
    if form.validate_on_submit():
        existing = User.query.filter_by(username=form.username.data).first()
        if existing:
            flash('Username already taken, try a different one.', 'danger')
            return redirect(url_for('register'))
        user = User(username=form.username.data, role=form.role.data)
        user.set_password(form.password.data)
        db.session.add(user)
        db.session.commit()
        flash('Registration successful. You can now login.', 'success')
        return redirect(url_for('login'))
    return render_template("register.html", form=form)


@app.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('teacher_dashboard') if current_user.role=='teacher' else url_for('student_dashboard'))
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(username=form.username.data).first()
        if user and user.check_password(form.password.data):
            login_user(user)
            flash('Logged in successfully!', 'success')
            return redirect(url_for('teacher_dashboard') if user.role=='teacher' else url_for('student_dashboard'))
        else:
            flash('Invalid username or password', 'danger')
    return render_template("login.html", form=form)


@app.route("/logout")
@login_required
def logout():
    logout_user()
    flash('You have been logged out.', 'info')
    return redirect(url_for('landing'))


# ------------- Teacher Dashboard --------------
@app.route("/teacher_dashboard")
@login_required
def teacher_dashboard():
    if current_user.role != 'teacher':
        abort(403)
    tests = Test.query.filter_by(teacher_id=current_user.id).order_by(Test.created_at.desc()).all()
    return render_template("teacher_dashboard.html", tests=tests)


@app.route("/create_test", methods=["GET", "POST"])
@login_required
def create_test():
    if current_user.role != 'teacher':
        abort(403)
    form = UploadTestForm()
    questions_json = request.form.get('questions_json')
    if form.validate_on_submit():
        
        if not questions_json:
            flash('Please add and save questions before submitting the test.', 'danger')
            return render_template("create_test.html", form=form,questions_json=questions_json)
        try:
            questions = json.loads(questions_json)
        except json.JSONDecodeError:
            flash('Failed to parse questions data. Please check your input.', 'danger')
            return render_template("create_test.html", form=form,questions_json=questions_json)

        new_test = Test(title=form.title.data.strip(), teacher_id=current_user.id)
        db.session.add(new_test)
        db.session.commit()

        for q in questions:
            content = q.get('content', '').strip()
            question_type = q.get('question_type')
            options = q.get('options', [])
            correct_answer = q.get('correct_answer', '').strip() if q.get('correct_answer') else ''
            q_obj = Question(
                test_id=new_test.id,
                content=content,
                question_type=question_type,
                options_json=json.dumps(options) if options else None,
                correct_answer=correct_answer
            )
            db.session.add(q_obj)
        db.session.commit()
        flash(f'Test "{new_test.title}" created successfully!', 'success')
        return redirect(url_for('teacher_dashboard'))

    return render_template("create_test.html", form=form,questions_json=questions_json)


@app.route("/test/<int:test_id>")
@login_required
def view_test(test_id):
    test = Test.query.get_or_404(test_id)
    questions = []
    for q in test.questions:
        options = json.loads(q.options_json) if q.options_json else []
        questions.append({
            'id': q.id,
            'content': q.content,
            'question_type': q.question_type,
            'options': options,
            'correct_answer': q.correct_answer,
        })
    return render_template("view_test.html", test=test, questions=questions)


@app.route("/take_test/<int:test_id>", methods=["GET", "POST"])
@login_required
def take_test(test_id):
    if current_user.role != 'student':
        abort(403)
    test = Test.query.get_or_404(test_id)
    questions = test.questions

    questions_data = []
    for q in questions:
        options = json.loads(q.options_json) if q.options_json else []
        questions_data.append({
            'id': q.id,
            'content': q.content,
            'question_type': q.question_type,
            'options': options,
            'correct_answer': q.correct_answer,
        })

    if request.method == 'POST':
        answers = {}
        for q in questions:
            ans = request.form.get(f'q_{q.id}')
            if ans is None:
                flash(f'Did not answer question {q.content}', 'danger')
                return render_template("take_test.html", test=test, questions=questions_data)
            answers[str(q.id)] = ans.strip()
        score = sum(1 for q in questions if answers.get(str(q.id)) == q.correct_answer)
        new_attempt = StudentTestAttempt(
            user_id=current_user.id,
            test_id=test.id,
            score=score,
            total=len(questions),
            answers_json=json.dumps(answers)
        )
        db.session.add(new_attempt)
        db.session.commit()
        flash(f'Test submitted! Your score: {score}/{len(questions)}', 'success')
        return redirect(url_for('student_dashboard'))

    return render_template("take_test.html", test=test, questions=questions_data)


@app.route("/student_dashboard")
@login_required
def student_dashboard():
    if current_user.role != 'student':
        abort(403)
    tests = Test.query.order_by(Test.created_at.desc()).all()
    return render_template("student_dashboard.html", tests=tests)


# Create tables and run
with app.app_context():
    db.create_all()

if __name__ == "__main__":
    app.run(debug=True)  