# ---

**🎓 Campus Chanakya**

### ***The AI-Powered Guardian & Advisor for University Life***

**Campus Chanakya** is a next-generation University ERP and Student Community platform designed to replace outdated portals with an intelligent, centralized assistant. Named after the legendary scholar, it uses **Google Gemini 1.5** to act as a wise "Chanakya," guiding students through academics, placements, and campus life.

## ---

**🚀 Key Features**

Campus Chanakya is not just a database; it is an **Agentic Workflow** system that actively helps students.

### **🧠 1\. AI-Powered "Chanakya" Advisor**

* **Attendance Strategist:** Not just a tracker. Students can ask *"Can I bunk tomorrow?"* and Chanakya analyzes their current attendance %, calculates the impact, and advises them (strict but helpful tone).  
* **Assignment Assistant:**  
  * **"Plan Mode":** Generates a step-by-step checklist to solve assignments without giving the answer.  
  * **"Explain Mode":** Explains complex concepts related to the assignment query.  
* **Personalized Club Recommendations:** Uses AI to match a student's varied interests (e.g., "I like coding and drama") with the specific culture of college clubs.

### **📢 2\. Smart Notice Board (OCR \+ AI)**

* **Automated Digitization:** Upload an image or PDF of a physical notice board.  
* **Intelligent Parsing:** Uses **OCR (EasyOCR)** to read the text.  
* **AI Metadata:** Gemini automatically generates a:  
  * Catchy Title (no more "Notice\_final.pdf")  
  * One-line summary  
  * Importance Score (0-100)  
  * Category tags (Exam, Fest, Admin)  
  * Extracted Deadlines (synced to calendar)

### **💼 3\. TPO & Placement Intelligence**

* **Resume vs. Job Match:** Automatically checks student eligibility (CGPA, Branch) against company criteria.  
* **Company Deep Dives:** Generates AI summaries of 50+ page company PPTs, highlighting "Core Focus," "Tech Stack," and "CTC Breakdown."  
* **Probable Questions:** Predicts interview questions based on company history and role.

### **🛡️ 4\. The "Clean Feed" Social Network**

* **AI Content Moderation:** Every post is pre-screened by Gemini. It blocks hate speech/toxicity while allowing constructive complaints.  
* **Auto-Categorization:** Automatically tags posts as "Lost & Found," "Event," or "Opinion."

### **📊 5\. Academic Core**

* **Result Analysis:** View SGPA/CGPA history and calculate **Class Rank** dynamically.  
* **Hybrid Authentication:** Supports first-time login via RegNo and secure password hashing for subsequent logins.

## ---

**🛠️ Tech Stack**

* **Backend:** Python, FastAPI  
* **AI Engine:** Google Gemini API (gemini-3-flash-preview)  
* **Database:** SQLite3 (Lightweight & Fast)  
* **OCR & File Processing:** EasyOCR, pdf2image, pypdf  
* **Authentication:** JWT (JSON Web Tokens) \+ Argon2 Hashing  
* **Background Tasks:** FastAPI BackgroundTasks for heavy OCR jobs

## ---

**⚙️ Installation & Setup**

### **Prerequisites**

* Python 3.9+  
* Google Gemini API Key

### **1\. Clone the Repository**

git clone https://github.com/yourusername/campus-chanakya.git  
cd campus-chanakya

### **2\. Create Virtual Environment**

python \-m venv venv  
source venv/bin/activate  \# On Windows: venv\\Scripts\\activate

### **3\. Install Dependencies**

pip install \-r requirements.txt

*(Make sure easyocr, fastapi, uvicorn, google-genai, python-multipart, pypdf, pdf2image are in your requirements.txt)*

### **4\. Configure Environment Variables**

Create a .env file in the root directory:

Ini, TOML

GEMINI\_API\_KEY\=your\_google\_gemini\_api\_key  
SECRET\_KEY\=your\_jwt\_secret\_key

### **5\. Initialize Database & Run**

The system auto-initializes the SQLite DB on first run.

uvicorn main:app \--reload

## ---

**📂 Project Structure**

├── main.py              \# Entry point & API Routes  
├── announcements.py     \# OCR & AI Notice processing  
├── attendance.py        \# Logic for attendance & "Bunk Advisor"  
├── assignment.py        \# Assignment handling & AI help  
├── feed.py              \# Social feed with AI Moderation  
├── clubs.py             \# Club recommendations logic  
├── tpo.py               \# Placement & Company analysis  
├── results.py           \# CGPA/SGPA & Rank calculation  
├── data/                \# Database & Upload storage  
└── .env                 \# API Keys

## ---

**🤖 AI Workflow Example (Notice Board)**

1. **Input:** Admin uploads a blurry photo of a notice about "End Sem Dates".  
2. **OCR Layer:** EasyOCR extracts raw text from the image.  
3. **GenAI Layer:** The text is sent to **Gemini Flash** with a system prompt: *"Extract the deadline, summarize this in 10 words, and rate urgency."*  
4. **Output:** JSON structure { "title": "End Sem Schedule", "deadline": "2025-11-20", "priority": "High" }.  
5. **Frontend:** Student sees a clean card with a "High Priority" badge.

## ---

**🔮 Future Roadmap**

* **Timetable Optimization:** AI suggestion for rescheduling canceled classes based on teacher/student availability.  
* **Alumni Connect:** Matching current students with alumni based on project stacks.  
* **Voice Assistant:** "Hey Chanakya, what's my attendance in Physics?"

### ---

**👨‍💻 Contributors**

* ### **Aayansh Niranjan– *The System Core* (Full Backend Development & API Integration)**

* ### **Aayush Thakur– *The Interface Sculptor* (Frontend Engineering & UI/UX Experience)**

* ### **Shashwat Agarwal – *The Neural Architect* (Database Architecture & AI Prompt Engineering)**

* ### **Adya Tripathi – *The Brand Alchemist* (Visual Identity, Logo & Creative Assets)**

### ---

