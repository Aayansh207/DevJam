import sqlite3
import json
import uuid
from datetime import datetime
from pathlib import Path

# --- Configuration ---
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
TPO_DB_PATH = DATA_DIR / "college.db"

# --- Schema Classes ---
class DriveSchema:
    def __init__(self, company_name, role, ctc, deadline, 
                 min_cgpa, eligible_branches, 
                 batch_years, apply_link, job_description=""):
        self.company_name = company_name
        self.role = role
        self.ctc = ctc
        self.deadline = deadline
        self.min_cgpa = float(min_cgpa)
        self.eligible_branches = eligible_branches # List e.g. ["CSE", "ECE"]
        self.batch_years = batch_years # List e.g. [2025]
        self.apply_link = apply_link
        self.job_description = job_description

# --- DATABASE SETUP ---
def init_tpo_tables():
    """Create TPO-specific tables in the existing college.db"""
    conn = sqlite3.connect(str(TPO_DB_PATH))
    cursor = conn.cursor()
    
    # 1. Drives Table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS tpo_drives (
        id TEXT PRIMARY KEY,
        company_name TEXT NOT NULL,
        role TEXT NOT NULL,
        ctc TEXT NOT NULL,
        deadline TEXT NOT NULL,
        min_cgpa REAL DEFAULT 0.0,
        eligible_branches TEXT, -- JSON
        batch_years TEXT,       -- JSON
        apply_link TEXT,
        job_description TEXT,
        created_at TEXT
    )
    ''')

    # 2. Interview Experiences
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS tpo_experiences (
        id TEXT PRIMARY KEY,
        student_name TEXT,
        company_name TEXT NOT NULL,
        role TEXT,
        year INTEGER,
        rounds_info TEXT, -- JSON
        questions TEXT,
        verdict TEXT,
        difficulty_rating INTEGER
    )
    ''')
    
    # 3. Applications Tracker
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS tpo_applications (
        id TEXT PRIMARY KEY,
        student_email TEXT,
        drive_id TEXT,
        status TEXT,
        applied_at TEXT
    )
    ''')

    conn.commit()
    conn.close()

# --- CORE LOGIC: DRIVES ---

def add_drive(drive_data: DriveSchema):
    """Post a new job opening."""
    conn = sqlite3.connect(str(TPO_DB_PATH))
    cursor = conn.cursor()
    
    drive_id = str(uuid.uuid4())
    created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    # Serialize lists to JSON
    branches_json = json.dumps(drive_data.eligible_branches)
    batches_json = json.dumps(drive_data.batch_years)
    
    cursor.execute('''
        INSERT INTO tpo_drives (id, company_name, role, ctc, deadline, min_cgpa, 
                                eligible_branches, batch_years, apply_link, job_description, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (drive_id, drive_data.company_name, drive_data.role, drive_data.ctc, 
          drive_data.deadline, drive_data.min_cgpa, branches_json, batches_json, 
          drive_data.apply_link, drive_data.job_description, created_at))
    
    conn.commit()
    conn.close()
    return drive_id

def get_all_drives(active_only=True):
    """Fetch drives with JSON parsing."""
    conn = sqlite3.connect(str(TPO_DB_PATH))
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    query = "SELECT * FROM tpo_drives"
    if active_only:
        today = datetime.now().strftime("%Y-%m-%d")
        query += f" WHERE deadline >= '{today}'"
    
    query += " ORDER BY deadline ASC"
    
    cursor.execute(query)
    rows = cursor.fetchall()
    
    drives = []
    for row in rows:
        d = dict(row)
        # Safe JSON decoding
        try:
            d['eligible_branches'] = json.loads(d['eligible_branches'])
            d['batch_years'] = json.loads(d['batch_years'])
        except:
            d['eligible_branches'] = []
            d['batch_years'] = []
        drives.append(d)
        
    conn.close()
    return drives

# --- CORE LOGIC: ELIGIBILITY ---

def check_student_eligibility(student_email: str, drive_id: str):
    """
    Checks if a student can apply.
    NOTE: Skipping CGPA check as per instruction (separate DB later).
    """
    conn = sqlite3.connect(str(TPO_DB_PATH))
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    # 1. Fetch Student
    cursor.execute("SELECT * FROM students WHERE email = ?", (student_email,))
    row = cursor.fetchone()
    
    if not row:
        conn.close()
        return False, "Student profile not found."
    
    student = dict(row) # Convert to dict for safe access

    # 2. Fetch Drive
    cursor.execute("SELECT * FROM tpo_drives WHERE id = ?", (drive_id,))
    drive_row = cursor.fetchone()
    if not drive_row:
        conn.close()
        return False, "Drive not found."
    
    drive = dict(drive_row)
    conn.close()
    
    # 3. Logic Checks
    
    # CHECK 1: BRANCH
    # Assuming 'eligible_branches' is like ["CSE", "ECE"]
    allowed_branches = json.loads(drive['eligible_branches'])
    # Map 'CSE' from student dict to allowed list
    student_dept = student.get('dept', 'Unknown') 
    if student_dept not in allowed_branches:
        return False, f"Branch '{student_dept}' not eligible."
        
    # CHECK 2: BATCH YEAR
    # Drive has 'batch_years' e.g. [2026]
    allowed_batches = json.loads(drive['batch_years'])
    
    # Calculate Student Batch:
    # Current logic: If student is Year 4 (in 2026), Batch is 2026.
    # If student is Year 1 (in 2026), Batch is 2029.
    current_year_val = student.get('year', 0)
    current_calendar_year = datetime.now().year
    # Adjust logic based on when the academic year starts.
    # Assuming Academic Year 2025-2026 -> 4th Year passout is 2026.
    student_batch = current_calendar_year + (4 - current_year_val)
    
    # If using direct batch input in student table, replace logic above.
    if student_batch not in allowed_batches:
         return False, f"Batch {student_batch} not eligible."

    # CHECK 3: CGPA (SKIPPED)
    # required_cgpa = drive['min_cgpa']
    # student_cgpa = student.get('cgpa', 0.0)
    # if student_cgpa < required_cgpa: return False, "Low CGPA"
    
    return True, "Eligible"

# --- CORE LOGIC: EXPERIENCES ---

def add_experience(student_name, company, role, year, questions, verdict):
    conn = sqlite3.connect(str(TPO_DB_PATH))
    cursor = conn.cursor()
    
    exp_id = str(uuid.uuid4())
    cursor.execute('''
        INSERT INTO tpo_experiences (id, student_name, company_name, role, year, questions, verdict)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    ''', (exp_id, student_name, company, role, year, questions, verdict))
    
    conn.commit()
    conn.close()
    return exp_id

def search_experiences(company_query: str = None):
    conn = sqlite3.connect(str(TPO_DB_PATH))
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    query = "SELECT * FROM tpo_experiences"
    params = []
    
    if company_query:
        query += " WHERE company_name LIKE ?"
        params.append(f"%{company_query}%")
        
    query += " ORDER BY year DESC"
    
    cursor.execute(query, tuple(params))
    rows = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return rows

# --- MOCK STATS ---
def get_placement_stats():
    return {
        "placement_percentage": 89,
        "average_package": "14.5 LPA",
        "highest_package": "58 LPA",
        "role_distribution": {"SDE": 65, "Analyst": 20, "Core": 15},
        "top_recruiters": ["Google", "Atlassian", "Oracle"]
    }