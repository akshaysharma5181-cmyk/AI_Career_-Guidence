from flask import Flask, render_template, request, redirect, url_for
import sqlite3
import json

app = Flask(__name__)

DATABASE = "career_guidance.db"

career_skills = {
    "Python Developer": ["Python", "SQL", "HTML", "CSS"],
    "Web Developer": ["HTML", "CSS", "JavaScript"],
    "Data Analyst": ["Python", "SQL", "Excel"],
    "Software Developer": ["Python", "SQL", "JavaScript", "Git"]
}

roadmaps = {
    "Python Developer": [
        "Learn Python basics",
        "Practice Python functions and OOP",
        "Learn SQL and databases",
        "Build a Flask project",
        "Learn Git and GitHub"
    ],

    "Web Developer": [
        "Learn HTML basics",
        "Learn CSS and responsive design",
        "Learn JavaScript",
        "Build a website",
        "Learn Git and GitHub"
    ],

    "Data Analyst": [
        "Learn Python basics",
        "Learn Excel",
        "Learn SQL",
        "Learn data analysis using Pandas",
        "Build a data analysis project"
    ],

    "Software Developer": [
        "Learn programming fundamentals",
        "Practice problem solving",
        "Learn SQL",
        "Learn Git and GitHub",
        "Build software projects"
    ]
}


def get_db_connection():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn


def create_table():
    conn = get_db_connection()

    conn.execute("""
        CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            skills TEXT,
            career TEXT,
            completed TEXT
        )
    """)

    conn.commit()
    conn.close()


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/assessment")
def assessment():
    return render_template("assessment.html")


@app.route("/result", methods=["POST"])
def result():

    name = request.form.get("student_name", "").strip()
    skills = request.form.getlist("skills")
    career = request.form.get("career_goal")

    skills = list(dict.fromkeys(
        skill.strip() for skill in skills if skill.strip()
    ))

    if not name or career not in career_skills:
        return "Please enter a valid name and career goal.", 400

    if len(skills) > 30 or any(len(skill) > 50 for skill in skills):
        return "Please enter fewer or shorter skills.", 400

    conn = get_db_connection()

    cursor = conn.execute("""
        INSERT INTO students (name, skills, career, completed)
        VALUES (?, ?, ?, ?)
    """, (name, json.dumps(skills), career, json.dumps([])))

    student_id = cursor.lastrowid

    conn.commit()
    conn.close()

    return redirect(url_for("show_result", student_id=student_id))


@app.route("/result/<int:student_id>")
def show_result(student_id):

    conn = get_db_connection()

    student = conn.execute(
        "SELECT * FROM students WHERE id = ?",
        (student_id,)
    ).fetchone()

    conn.close()

    if student is None:
        return "Student not found", 404

    skills = json.loads(student["skills"])
    completed = json.loads(student["completed"])
    career = student["career"]

    required = career_skills[career]

    missing_skills = [
        skill for skill in required
        if skill.lower() not in [s.lower() for s in skills]
    ]

    roadmap = roadmaps[career]

    return render_template(
        "result.html",
        student=student,
        skills=skills,
        career=career,
        required=required,
        missing_skills=missing_skills,
        roadmap=roadmap,
        completed=completed
    )


@app.route("/progress/<int:student_id>", methods=["POST"])
def update_progress(student_id):

    completed = request.form.getlist("completed")

    conn = get_db_connection()

    student = conn.execute(
        "SELECT career FROM students WHERE id = ?",
        (student_id,)
    ).fetchone()

    if student is None:
        conn.close()
        return "Student not found", 404

    allowed_tasks = roadmaps[student["career"]]

    completed = [
        task for task in completed
        if task in allowed_tasks
    ]

    conn.execute(
        "UPDATE students SET completed = ? WHERE id = ?",
        (json.dumps(completed), student_id)
    )

    conn.commit()
    conn.close()

    return redirect(url_for("show_result", student_id=student_id))


if __name__ == "__main__":
    create_table()
    app.run(debug=True)