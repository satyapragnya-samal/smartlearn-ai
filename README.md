# 🤖 SmartLearn AI - Your Intelligent Study Companion

SmartLearn AI is a full-stack educational platform designed to enhance the learning experience using Generative AI. Built for students, by a student, it transforms static study materials into interactive learning modules.

🚀 **Live Demo:**  https://smartlearn-ai-9b7d.onrender.com

---

## ✨ Key Features

* **📄 AI PDF Assistant:** Upload academic PDFs to get instant summaries, key topics, and simplified explanations.
* **🧠 Intelligent Quiz Generation:** Automatically generates MCQs from uploaded documents or specific topics using Google Gemini 3.1.
* **📊 Performance Dashboard:** Track your learning progress with real-time XP (Experience Points) and activity graphs.
* **🛤️ Personalized Roadmaps:** AI-generated 4-week study plans tailored to your skill level.
* **💻 Integrated Code Editor:** A built-in Python editor to practice coding without leaving the platform.
* **🔐 Secure Authentication:** Full user lifecycle management including registration, login, and session persistence.

---

## 🛠️ Tech Stack

| Layer | Technology |
| :--- | :--- |
| **Backend** | Python (Flask) |
| **Frontend** | HTML5, CSS3, JavaScript |
| **Database** | SQLAlchemy (SQLite) |
| **AI Engine** | Google Gemini 3.1 Flash-Lite |
| **Deployment** | Render, GitHub |
| **Libraries** | PyPDF2, Werkzeug (Security), Flask-Login |

---

## 🏗️ Architecture & Logic

SmartLearn AI follows a modular Flask architecture:
1.  **AI Integration:** Utilizes the `google-generativeai` SDK to process text prompts and return structured JSON for quizzes.
2.  **Data Persistence:** Uses a relational SQLite database to store user profiles, hashed passwords, and study activities.
3.  **Security:** Implements `PBKDF2` password hashing and protected routes using `Flask-Login`.

---

## ⚙️ Installation & Local Setup

1. **Clone the repository:**
   ```bash
   git clone [https://github.com/satyapragnya-samal/smartlearn-ai.git](https://github.com/satyapragnya-samal/smartlearn-ai.git)
   cd smartlearn-ai
