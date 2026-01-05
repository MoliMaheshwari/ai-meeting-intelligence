# AI Meeting Intelligence Platform

An end-to-end AI-powered meeting assistant that automates transcription, summarization, and action item extraction from recorded meetings.

This project focuses on building a practical, production-style ML pipeline that combines speech-to-text, NLP-based summarization, and task extraction, exposed via a clean full-stack web application.

---

## 🚀 Features

- 🎙️ **Speech-to-text transcription** using OpenAI Whisper (local inference)
- 📝 **Abstractive meeting summarization** using HuggingFace BART/T5
- ✅ **Action item extraction** using rule-based NLP techniques
- 📦 **Robust audio preprocessing** with pydub + ffmpeg
- 🗃️ **Persistent storage** using SQLite
- 🖥️ **Interactive React dashboard** with dark mode and tab-based navigation

---

## 🛠️ Tech Stack

### Backend
- Python
- Flask (REST APIs)
- SQLite
- OpenAI Whisper (ASR)
- HuggingFace Transformers (BART/T5)
- pydub + ffmpeg (audio preprocessing)

### Frontend
- React
- JavaScript
- HTML / CSS

---

## ⚙️ Setup Instructions

### Backend Setup

```bash
cd backend
py -3.10 -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
Ensure ffmpeg is installed and available in your system PATH.

Run the backend:

bash
Copy code
python app.py
The backend will start on:

cpp
Copy code
http://127.0.0.1:5000
Frontend Setup
bash
Copy code
cd frontend
npm install
npm start
The frontend will run on:

arduino
Copy code
http://localhost:3000
🧠 How the System Works
User uploads an audio file (MP3 / WAV / M4A)

Audio is converted to 16kHz mono WAV using pydub + ffmpeg

Whisper generates a text transcript

Transcript is stored in SQLite

HuggingFace BART/T5 generates a concise summary

Rule-based NLP extracts action items from the transcript

Results are displayed in a React dashboard

📊 Key Learnings
Designing robust audio preprocessing pipelines for real-world data

Running local ASR models efficiently

Applying transformer-based summarization models

Building rule-based NLP systems for structured information extraction

Deploying ML pipelines end-to-end with a full-stack architecture

🔮 Future Improvements
Named Entity Recognition (NER) for improved task ownership detection

LLM-based structured extraction

Vector search over meeting history (RAG)

Analytics dashboard (sentiment, speaker insights)

Slack / Email integrations