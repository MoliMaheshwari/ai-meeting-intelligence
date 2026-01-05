import os
import datetime
import sqlite3
import subprocess
import re
from flask import Flask, request, jsonify
from flask_cors import CORS
from werkzeug.utils import secure_filename
import whisper
from transformers import pipeline

# Config
UPLOAD_FOLDER = 'uploads'
ALLOWED_EXTENSIONS = {'wav', 'mp3', 'm4a', 'flac', 'ogg', 'webm'}
DB_PATH = 'meetings.db'
MODEL_NAME = 'small'   # tiny/base/small/medium/large

# Helpers
def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def chunk_text(text, max_words=400):
    words = text.split()
    chunks = []
    for i in range(0, len(words), max_words):
        chunks.append(" ".join(words[i:i+max_words]))
    return chunks

def extract_tasks_from_text(text):
    """
    Simple rule-based action extractor.
    Finds sentences with 'will', 'to do', 'assigned to', etc.
    """
    sentences = re.split(r'(?<=[.!?]) +', text)
    tasks = []
    for s in sentences:
        if any(keyword in s.lower() for keyword in ["will", "to do", "assigned to", "responsible for"]):
            owner = None
            words = s.split()
            if "will" in words:
                idx = words.index("will")
                if idx > 0:
                    owner = words[idx-1]
            tasks.append({"description": s.strip(), "owner": owner or "Unassigned"})
    return tasks

# Flask app
app = Flask(__name__)
CORS(app)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# DB init
def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''
        CREATE TABLE IF NOT EXISTS meetings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT,
            transcript TEXT
        )
    ''')
    c.execute('''
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            meeting_id INTEGER,
            description TEXT,
            owner TEXT,
            status TEXT DEFAULT 'pending',
            FOREIGN KEY(meeting_id) REFERENCES meetings(id)
        )
    ''')
    conn.commit()
    conn.close()

init_db()

# Load models
print('Loading Whisper model...')
model = whisper.load_model(MODEL_NAME)
print('Whisper loaded.')

SUMMARIZER_MODEL = "sshleifer/distilbart-cnn-12-6"
print(f'Loading summarizer {SUMMARIZER_MODEL}...')
summarizer = pipeline("summarization", model=SUMMARIZER_MODEL)
print('Summarizer ready.')

# Routes
from pydub import AudioSegment
from pydub import AudioSegment
import wave

@app.route('/api/upload', methods=['POST'])
def upload_audio():
    if 'file' not in request.files:
        return jsonify({'error': 'no file provided'}), 400

    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'empty filename'}), 400

    if not allowed_file(file.filename):
        return jsonify({'error': 'file type not allowed'}), 400

    # Save uploaded file
    filename = secure_filename(file.filename)
    saved_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    file.save(saved_path)

    # Convert to clean PCM WAV
    wav_path = os.path.splitext(saved_path)[0] + "_16k.wav"
    try:
        audio = AudioSegment.from_file(saved_path)  # decode any format
        audio = audio.set_frame_rate(16000).set_channels(1)
        audio.export(wav_path, format="wav", parameters=["-acodec", "pcm_s16le"])

        if not os.path.exists(wav_path) or os.path.getsize(wav_path) < 2000:
            return jsonify({"error": "Converted audio is empty"}), 400

        # Debug check WAV properties
        with wave.open(wav_path, 'rb') as wf:
            print("DEBUG: wav_path =", wav_path)
            print("DEBUG: nchannels =", wf.getnchannels())
            print("DEBUG: framerate =", wf.getframerate())
            print("DEBUG: nframes =", wf.getnframes())
            print("DEBUG: duration_sec =", wf.getnframes() / float(wf.getframerate()))

            if wf.getnframes() == 0:
                return jsonify({"error": "WAV has 0 frames after conversion"}), 400

    except Exception as e:
        return jsonify({"error": f"Audio conversion failed: {e}"}), 500

    # Run Whisper
    try:
        result = model.transcribe(wav_path)
        transcript = result.get('text', '').strip()
    except Exception as e:
        return jsonify({"error": f"transcription failed: {e}"}), 500

    # Save to DB
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    now = datetime.datetime.utcnow().isoformat()
    c.execute('INSERT INTO meetings (date, transcript) VALUES (?, ?)', (now, transcript))
    meeting_id = c.lastrowid
    conn.commit()
    conn.close()

    return jsonify({'meeting_id': meeting_id, 'transcript': transcript})




@app.route('/api/meetings', methods=['GET'])
def list_meetings():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('SELECT id, date, transcript FROM meetings ORDER BY id DESC')
    rows = c.fetchall()
    conn.close()
    return jsonify([{'id': r[0], 'date': r[1], 'transcript': r[2]} for r in rows])


@app.route('/api/summarize/<int:meeting_id>', methods=['GET'])
def summarize_meeting(meeting_id):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT transcript FROM meetings WHERE id=?", (meeting_id,))
    row = c.fetchone()
    conn.close()
    if not row: return jsonify({"error": "meeting not found"}), 404
    transcript = row[0] or ""
    if transcript.strip() == "": return jsonify({"error": "empty transcript"}), 400

    chunks = chunk_text(transcript, max_words=400)
    summaries = []
    for chunk in chunks:
        out = summarizer(chunk, max_length=150, min_length=30, do_sample=False)
        summaries.append(out[0].get("summary_text", "").strip())
    return jsonify({"meeting_id": meeting_id, "summary": "\n\n".join(summaries)})


@app.route('/api/extract_tasks/<int:meeting_id>', methods=['POST'])
def extract_tasks(meeting_id):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT transcript FROM meetings WHERE id=?", (meeting_id,))
    row = c.fetchone()
    if not row:
        conn.close()
        return jsonify({"error": "meeting not found"}), 404

    tasks = extract_tasks_from_text(row[0] or "")
    for t in tasks:
        c.execute("INSERT INTO tasks (meeting_id, description, owner, status) VALUES (?, ?, ?, ?)",
                  (meeting_id, t["description"], t["owner"], "pending"))
    conn.commit()
    conn.close()
    return jsonify({"extracted": tasks})


@app.route('/api/tasks', methods=['GET'])
def list_tasks():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT id, meeting_id, description, owner, status FROM tasks ORDER BY id DESC")
    rows = c.fetchall()
    conn.close()
    return jsonify([{"id": r[0], "meeting_id": r[1], "description": r[2], "owner": r[3], "status": r[4]} for r in rows])


@app.route('/api/tasks/<int:task_id>/toggle', methods=['POST'])
def toggle_task(task_id):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT status FROM tasks WHERE id=?", (task_id,))
    row = c.fetchone()
    if not row:
        conn.close()
        return jsonify({"error": "task not found"}), 404
    new_status = "done" if row[0] == "pending" else "pending"
    c.execute("UPDATE tasks SET status=? WHERE id=?", (new_status, task_id))
    conn.commit()
    conn.close()
    return jsonify({"task_id": task_id, "new_status": new_status})


@app.route('/api/debug_transcribe', methods=['GET'])
def debug_transcribe():
    # Pick a known-good file (replace with your test WAV path)
    wav_path = os.path.abspath("uploads/test_16k.wav")

    if not os.path.exists(wav_path):
        return jsonify({"error": f"File not found: {wav_path}"}), 404

    size = os.path.getsize(wav_path)
    if size < 2000:
        return jsonify({"error": f"File too small: {size} bytes"}), 400

    print("DEBUG: Trying Whisper on", wav_path, "size =", size)

    try:
        result = model.transcribe(wav_path)
        transcript = result.get("text", "").strip()
        return jsonify({"file": wav_path, "size": size, "transcript": transcript})
    except Exception as e:
        return jsonify({"error": f"Whisper failed: {str(e)}"}), 500



if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True, use_reloader=False)
