import sqlite3
import os
from google import genai
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
from dotenv import load_dotenv

load_dotenv()

class TimetableEntry(BaseModel):
    id: int
    day_of_week: str
    subject: str
    teacher: Optional[str]
    start_time: str
    end_time: str
    room_number: Optional[str]

class StudentAttendanceStatus(BaseModel):
    student_reg_no: str
    status: str

class BulkAttendanceRequest(BaseModel):
    timetable_id: int
    date: str  
    records: List[StudentAttendanceStatus]

class AIAdviceRequest(BaseModel):
    query: str

def init_attendance_db(db_path: str):
    """Creates the attendance_logs table if it doesn't exist."""
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS attendance_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_reg_no TEXT NOT NULL,
            timetable_id INTEGER NOT NULL,
            date TEXT NOT NULL,
            status TEXT NOT NULL CHECK(status IN ('Present', 'Absent', 'Cancelled')),
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(student_reg_no) REFERENCES students(reg_no),
            FOREIGN KEY(timetable_id) REFERENCES timetable(id),
            UNIQUE(student_reg_no, timetable_id, date)
        )
    """)
    conn.commit()
    conn.close()

def fetch_student_timetable(conn: sqlite3.Connection, user: sqlite3.Row) -> List[Dict]:
    """Queries the timetable based on student's year and section."""
    student_year = user['year']
    student_section = user['section']
    
    cursor = conn.cursor()
    cursor.execute("""
        SELECT 
            t.id, 
            t.day_of_week, 
            t.subject, 
            tech.name as teacher, 
            t.start_time, 
            t.end_time, 
            t.room_number
        FROM timetable t
        LEFT JOIN teachers tech ON t.teacher_id = tech.id
        WHERE t.year = ? AND t.section = ?
        ORDER BY 
            CASE 
                WHEN t.day_of_week = 'Monday' THEN 1
                WHEN t.day_of_week = 'Tuesday' THEN 2
                WHEN t.day_of_week = 'Wednesday' THEN 3
                WHEN t.day_of_week = 'Thursday' THEN 4
                WHEN t.day_of_week = 'Friday' THEN 5
                WHEN t.day_of_week = 'Saturday' THEN 6
                ELSE 7
            END, t.start_time
    """, (student_year, student_section))
    
    return [dict(row) for row in cursor.fetchall()]


def fetch_class_roster(conn: sqlite3.Connection, timetable_id: int) -> Dict:
    """
    1. Gets Year/Section from the Timetable ID.
    2. Fetches all students belonging to that Year/Section.
    """
    cursor = conn.cursor()
    cursor.execute("SELECT year, section, subject FROM timetable WHERE id = ?", (timetable_id,))
    class_info = cursor.fetchone()
    
    if not class_info:
        return {"error": "Timetable ID not found"}

    target_year = class_info['year']
    target_section = class_info['section']

    cursor.execute("""
        SELECT reg_no, name, email 
        FROM students 
        WHERE year = ? AND section = ?
        ORDER BY reg_no ASC
    """, (target_year, target_section))
    
    students = [dict(row) for row in cursor.fetchall()]
    
    return {
        "subject": class_info['subject'],
        "year": target_year,
        "section": target_section,
        "students": students
    }

def mark_bulk_attendance(conn: sqlite3.Connection, timetable_id: int, date: str, records: List[StudentAttendanceStatus]):
    """
    Takes a list of students and marks them all in one transaction.
    """
    cursor = conn.cursor()
    
    try:
        data_to_insert = [
            (record.student_reg_no, timetable_id, date, record.status)
            for record in records
        ]
        
        cursor.executemany("""
            INSERT INTO attendance_logs (student_reg_no, timetable_id, date, status)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(student_reg_no, timetable_id, date) 
            DO UPDATE SET status=excluded.status
        """, data_to_insert)
        
        conn.commit()
        return {"status": "success", "message": f"Marked attendance for {len(records)} students."}
        
    except Exception as e:
        conn.rollback()
        raise e

def calculate_attendance_stats(conn: sqlite3.Connection, user: sqlite3.Row) -> List[Dict]:
    """Calculates percentage stats per subject."""
    cursor = conn.cursor()
    cursor.execute("""
        SELECT 
            t.subject,
            COUNT(CASE WHEN a.status = 'Present' THEN 1 END) as present_count,
            COUNT(CASE WHEN a.status = 'Absent' THEN 1 END) as absent_count
        FROM attendance_logs a
        JOIN timetable t ON a.timetable_id = t.id
        WHERE a.student_reg_no = ? AND a.status != 'Cancelled'
        GROUP BY t.subject
    """, (user['reg_no'],))
    
    stats = []
    for row in cursor.fetchall():
        total = row['present_count'] + row['absent_count']
        pct = (row['present_count'] / total * 100) if total > 0 else 0
        stats.append({
            "subject": row['subject'],
            "present": row['present_count'],
            "absent": row['absent_count'],
            "total": total,
            "percentage": round(pct, 2)
        })
    return stats

def get_ai_advice(conn: sqlite3.Connection, user: sqlite3.Row, query: str) -> str:
    """Generates advice using the Google GenAI SDK."""
    stats = calculate_attendance_stats(conn, user)
    timetable = fetch_student_timetable(conn, user)
    
    # 1. Check API Key explicitly before crashing
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        print("❌ CRITICAL ERROR: 'GEMINI_API_KEY' not found. Check your .env file.")
        return "Chanakya is currently offline. (System Error: API Key Missing)"

    prompt = f"""
    Role: You are 'Campus Chanakya', a smart university advisor.
    User: {user['name']}
    Query: "{query}"
    Attendance Stats: {stats}
    Timetable: {timetable}
    
    Task: Advise the student based on their attendance. 
    - Warning if attendance < 75%.
    - If asking to bunk, calculate impact.
    - Keep it under 100 words.
    - Tone: Helpful but strict about academic discipline.
    - The reply should be in HTML format which can be sirectly printed on the screen and hence get proper bold text and etc.
    - The text should be like a chanakya is advising and the last line should always be Chanakya advises : "The advise"
    """
    
    try:
        # 2. Initialize Client
        client = genai.Client(api_key=api_key)
        
        response = client.models.generate_content(
            model='gemini-3-flash-preview', 
            contents=prompt
        )
        return response.text
        
    except Exception as e:
        # Log the full error to your terminal so you can see it
        print(f"❌ AI Generation Error: {str(e)}")
        return f"Chanakya is offline. Error: {str(e)}"
    
def fetch_attendance_history(conn: sqlite3.Connection, user: sqlite3.Row, subject_filter: Optional[str] = None) -> List[Dict]:
    """
    Fetches attendance logs, optionally filtered by a specific subject.
    """
    cursor = conn.cursor()
    
    base_query = """
        SELECT 
            a.date,
            a.status,
            t.subject,
            t.start_time,
            t.end_time
        FROM attendance_logs a
        JOIN timetable t ON a.timetable_id = t.id
        WHERE a.student_reg_no = ?
    """
    
    params = [user['reg_no']]

    if subject_filter:
        base_query += " AND t.subject = ?"
        params.append(subject_filter)
        
    base_query += " ORDER BY a.date DESC, t.start_time ASC"

    cursor.execute(base_query, tuple(params))
    
    history = []
    for row in cursor.fetchall():
        history.append({
            "date": row['date'],
            "status": row['status'],
            "subject": row['subject'],
            "time": f"{row['start_time']} - {row['end_time']}"
        })
    return history