import sqlite3
import google.generativeai as genai
import os
from pathlib import Path

# Config
BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "data" / "college.db"

# Setup AI
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
if GEMINI_API_KEY:
    genai.configure(api_key=GEMINI_API_KEY)

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

# =======================
# PROFESSOR FUNCTIONS
# =======================

def get_teacher_classes(teacher_id: str):
    """
    Finds which classes the teacher teaches by looking at the timetable.
    Returns unique combinations of Subject + Section + Year.
    """
    conn = get_db()
    cursor = conn.cursor()
    
    # Assuming 'timetable' has columns: subject, section, year, teacher_id
    query = """
        SELECT DISTINCT subject, section, year 
        FROM timetable 
        WHERE teacher_id = ?
    """
    cursor.execute(query, (teacher_id,))
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]

def create_assignment(data: dict):
    conn = get_db()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            INSERT INTO assignments (teacher_id, subject, section, year, title, description, deadline)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            data['teacher_id'], data['subject'], data['section'], 
            data['year'], data['title'], data['description'], data['deadline']
        ))
        conn.commit()
        return True, "Assignment posted"
    except Exception as e:
        return False, str(e)
    finally:
        conn.close()

# =======================
# STUDENT FUNCTIONS
# =======================

def get_student_assignments(reg_no: str):
    """
    Fetches assignments that match the student's Year and Section.
    """
    conn = get_db()
    cursor = conn.cursor()
    
    # 1. Get Student's Metadata
    cursor.execute("SELECT section, year FROM students WHERE reg_no = ?", (reg_no,))
    student = cursor.fetchone()
    
    if not student:
        conn.close()
        return []

    # 2. Find matching assignments
    query = """
        SELECT a.*, t.name as teacher_name 
        FROM assignments a
        LEFT JOIN teachers t ON a.teacher_id = t.id
        WHERE a.section = ? AND a.year = ?
        ORDER BY a.deadline ASC
    """
    cursor.execute(query, (student['section'], student['year']))
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]

# =======================
# STUDENT AI FEATURES
# =======================

def ai_get_help(assignment_desc: str, student_query: str, mode: str):
    """
    mode 'explain': Explains a concept in the assignment.
    mode 'plan': Breaks the assignment into steps.
    """
    if not GEMINI_API_KEY:
        return "AI Service Unavailable (API Key missing)."

    model = genai.GenerativeModel('gemini-pro')

    if mode == "plan":
        prompt = f"""
        You are a helpful teaching assistant.
        The student has this assignment: "{assignment_desc}"
        
        Create a step-by-step checklist/action plan for the student to solve this. 
        Do NOT solve it for them. Just list the logical steps they need to take.
        Keep it encouraging and brief.
        """
    else: # Explain mode
        prompt = f"""
        You are a helpful teaching assistant.
        Assignment Context: "{assignment_desc}"
        
        The student asks: "{student_query}"
        
        Explain this concept simply in the context of the assignment. 
        Do not give the direct code answer, but explain the logic or theory so they can solve it.
        """

    try:
        response = model.generate_content(prompt)
        return response.text
    except Exception as e:
        return f"AI Error: {str(e)}"