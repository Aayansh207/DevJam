import sqlite3
import json
import uuid
import random
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional, Tuple

# --- Configuration ---
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
TPO_DB_PATH = DATA_DIR / "college.db"

# Ensure data dir exists
DATA_DIR.mkdir(parents=True, exist_ok=True)

# --- Database Initialization ---
def init_tpo_tables():
    """
    Creates tables for Companies, Questions, and TPO specific data.
    """
    conn = sqlite3.connect(str(TPO_DB_PATH))
    cursor = conn.cursor()
    
    # 1. Companies Table (Managed by TPO)
    # Stores the raw "PPT Text" which the AI will summarize
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS tpo_companies (
        id TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        ctc_inr TEXT NOT NULL,  -- e.g. "15,00,000"
        roles TEXT NOT NULL,    -- JSON list: ["SDE", "Analyst"]
        min_cgpa REAL,
        eligible_branches TEXT, -- JSON list: ["CSE", "ECE"]
        ppt_full_text TEXT,     -- The long text from the TPO's PPT
        ai_summary TEXT,        -- The AI generated brief
        visit_date TEXT,
        status TEXT DEFAULT 'Upcoming' -- Upcoming, Active, Closed
    )
    ''')

    # 2. Question Bank (For Probable Questions)
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS tpo_questions (
        id TEXT PRIMARY KEY,
        company_id TEXT,
        question_text TEXT,
        topic TEXT,            -- e.g., "DSA", "System Design", "HR"
        frequency_rating INTEGER DEFAULT 1, -- How often this is asked
        year_asked INTEGER
    )
    ''')

    conn.commit()
    conn.close()

# --- AI Helper Functions ---

def _generate_mock_ai_summary(text: str, company_name: str) -> str:
    """
    Simulates an AI summarizer. 
    In a real app, you would send 'text' to OpenAI/Gemini API here.
    """
    # Simple logic to extract key sentences for the hackathon demo
    sentences = text.split('.')
    summary = f"🤖 **AI Summary for {company_name}:**\n\n"
    
    # Extract "Goal" or "Focus"
    focus = next((s for s in sentences if "focus" in s or "vision" in s), sentences[0])
    summary += f"📌 **Core Focus:** {focus.strip()}.\n"
    
    # Extract "Key Technologies"
    tech_keywords = ["Python", "Java", "AI", "Cloud", "Blockchain", "Data"]
    found_tech = [t for t in tech_keywords if t.lower() in text.lower()]
    if found_tech:
        summary += f"🛠️ **Tech Stack:** {', '.join(found_tech)}\n"
    
    summary += "\n✨ **Key Takeaway:** This company values problem-solving and innovation."
    return summary

# --- TPO Admin Functions (The Power Users) ---

def add_company_drive(name: str, ctc: str, roles: List[str], 
                      min_cgpa: float, branches: List[str], 
                      ppt_text: str, visit_date: str):
    """
    TPO adds a company. The AI Summary is generated automatically here.
    """
    conn = sqlite3.connect(str(TPO_DB_PATH))
    cursor = conn.cursor()
    
    comp_id = str(uuid.uuid4())
    
    # Generate AI Summary instantly
    ai_summary = _generate_mock_ai_summary(ppt_text, name)
    
    cursor.execute('''
        INSERT INTO tpo_companies 
        (id, name, ctc_inr, roles, min_cgpa, eligible_branches, ppt_full_text, ai_summary, visit_date)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (comp_id, name, ctc, json.dumps(roles), min_cgpa, 
          json.dumps(branches), ppt_text, ai_summary, visit_date))
    
    conn.commit()
    conn.close()
    return {"status": "success", "id": comp_id, "ai_summary": ai_summary}

def update_company_status(company_id: str, status: str):
    """TPO can change status to 'Active' or 'Closed'"""
    conn = sqlite3.connect(str(TPO_DB_PATH))
    cursor = conn.cursor()
    cursor.execute("UPDATE tpo_companies SET status = ? WHERE id = ?", (status, company_id))
    conn.commit()
    conn.close()

def add_probable_question(company_id: str, question: str, topic: str, year: int):
    """Populate the previous year questions database"""
    conn = sqlite3.connect(str(TPO_DB_PATH))
    cursor = conn.cursor()
    qid = str(uuid.uuid4())
    cursor.execute("INSERT INTO tpo_questions VALUES (?, ?, ?, ?, ?, ?)", 
                   (qid, company_id, question, topic, 5, year)) # 5 is high frequency default
    conn.commit()
    conn.close()

# --- Student Features ---

def get_dashboard_data():
    """
    Returns list of companies with their basic info.
    Does NOT return the full text to keep it light.
    """
    conn = sqlite3.connect(str(TPO_DB_PATH))
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    cursor.execute("SELECT id, name, ctc_inr, roles, visit_date, status FROM tpo_companies ORDER BY visit_date ASC")
    rows = [dict(row) for row in cursor.fetchall()]
    
    # Parse JSON roles for frontend
    for r in rows:
        r['roles'] = json.loads(r['roles'])
        
    conn.close()
    return rows

def get_company_deep_dive(company_id: str, student_cgpa: float, student_branch: str):
    """
    This is what runs when a student clicks on "Amazon".
    Returns:
    1. AI Summary
    2. Eligibility Verdict (Calculated)
    3. Probable Questions
    """
    conn = sqlite3.connect(str(TPO_DB_PATH))
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    # 1. Fetch Company Details
    cursor.execute("SELECT * FROM tpo_companies WHERE id = ?", (company_id,))
    comp = dict(cursor.fetchone())
    
    # 2. Fetch Probable Questions (Analytics)
    cursor.execute('''
        SELECT question_text, topic, frequency_rating 
        FROM tpo_questions 
        WHERE company_id = ? 
        ORDER BY frequency_rating DESC LIMIT 5
    ''', (company_id,))
    questions = [dict(row) for row in cursor.fetchall()]
    
    conn.close()
    
    # 3. Analyze Eligibility
    eligible_branches = json.loads(comp['eligible_branches'])
    min_cgpa = comp['min_cgpa']
    
    is_eligible = True
    reasons = []
    
    if student_cgpa < min_cgpa:
        is_eligible = False
        reasons.append(f"Your CGPA ({student_cgpa}) is lower than required ({min_cgpa})")
        
    if student_branch not in eligible_branches:
        is_eligible = False
        reasons.append(f"Branch {student_branch} is not eligible. Open for: {', '.join(eligible_branches)}")
        
    eligibility_status = {
        "eligible": is_eligible,
        "message": "You are a perfect fit! 🚀" if is_eligible else "Not Eligible",
        "reasons": reasons
    }
    
    return {
        "company_name": comp['name'],
        "ctc": comp['ctc_inr'],
        "roles": json.loads(comp['roles']),
        "ai_summary_of_ppt": comp['ai_summary'], # <--- The AI Summary
        "full_ppt_text": comp['ppt_full_text'],
        "eligibility_analysis": eligibility_status,
        "probable_interview_questions": questions
    }
