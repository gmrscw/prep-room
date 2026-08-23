import os
from dotenv import load_dotenv
from flask import Flask, render_template, request, jsonify, session, redirect, url_for

from interview_bot import db, groq_client
from interview_bot.resume_index import ResumeIndex

load_dotenv()  # loads GROQ_API_KEY / SECRET_KEY from a .env file if present

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-secret-change-me")

# In-memory resume indices keyed by session id (rebuilt from DB on restart if missing)
_resume_indices = {}


def get_resume_index(session_id, resume_text):
    if session_id not in _resume_indices:
        _resume_indices[session_id] = ResumeIndex(resume_text)
    return _resume_indices[session_id]


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/session/new", methods=["POST"])
def new_session():
    role = request.form.get("role", "").strip()
    level = request.form.get("level", "Entry-level")
    mode = request.form.get("mode", "technical")
    resume_text = request.form.get("resume_text", "").strip()

    if not role:
        return jsonify({"error": "Target role is required."}), 400

    session_id = db.create_session(role, level, mode, resume_text or None)
    if resume_text:
        get_resume_index(session_id, resume_text)

    return jsonify({"session_id": session_id, "redirect": url_for("interview", session_id=session_id)})


@app.route("/interview/<int:session_id>")
def interview(session_id):
    s = db.get_session(session_id)
    if not s:
        return redirect(url_for("index"))
    exchanges = db.get_exchanges(session_id)
    return render_template("interview.html", session=s, exchanges=exchanges)


@app.route("/api/interview/<int:session_id>/next", methods=["POST"])
def next_question(session_id):
    s = db.get_session(session_id)
    if not s:
        return jsonify({"error": "Session not found."}), 404
    if s["status"] != "active":
        return jsonify({"error": "Session already finished."}), 400

    history = db.get_exchanges(session_id)

    resume_context = ""
    if s.get("resume_text"):
        idx = get_resume_index(session_id, s["resume_text"])
        resume_context = idx.top_context(s["role"])

    question = groq_client.generate_question(
        role=s["role"], level=s["level"], mode=s["mode"],
        resume_snippets=resume_context, history=history,
    )
    seq = len(history) + 1
    exchange_id = db.add_exchange(session_id, seq, question)

    return jsonify({"exchange_id": exchange_id, "seq": seq, "question": question})


@app.route("/api/interview/<int:session_id>/answer", methods=["POST"])
def submit_answer(session_id):
    s = db.get_session(session_id)
    if not s:
        return jsonify({"error": "Session not found."}), 404

    data = request.get_json(force=True)
    exchange_id = data.get("exchange_id")
    answer = (data.get("answer") or "").strip()
    question = data.get("question", "")

    if not exchange_id or not answer:
        return jsonify({"error": "exchange_id and answer are required."}), 400

    result = groq_client.evaluate_answer(question, answer, s["role"], s["level"])
    db.submit_answer(
        exchange_id, answer,
        score=result.get("score"),
        feedback={
            "strengths": result.get("strengths", ""),
            "improvements": result.get("improvements", ""),
            "verdict": result.get("verdict", ""),
        },
    )
    return jsonify({"evaluation": result})


@app.route("/api/interview/<int:session_id>/finish", methods=["POST"])
def finish_interview(session_id):
    s = db.get_session(session_id)
    if not s:
        return jsonify({"error": "Session not found."}), 404

    exchanges = db.get_exchanges(session_id)
    answered = [e for e in exchanges if e.get("answer")]

    if not answered:
        report = {"overall_score": 0, "verdict": "NOT READY",
                   "summary": "No questions were answered in this session.",
                   "top_strength": "", "top_improvement": ""}
    else:
        report = groq_client.generate_final_report(s["role"], s["level"], answered)

    db.finish_session(
        session_id,
        overall_score=report.get("overall_score"),
        verdict=report.get("verdict"),
        summary=report.get("summary"),
    )
    return jsonify({"redirect": url_for("report", session_id=session_id)})


@app.route("/report/<int:session_id>")
def report(session_id):
    s = db.get_session(session_id)
    if not s:
        return redirect(url_for("index"))
    exchanges = db.get_exchanges(session_id)
    return render_template("report.html", session=s, exchanges=exchanges)


@app.route("/history")
def history():
    sessions = db.list_sessions()
    return render_template("history.html", sessions=sessions)


# Database initialize (gunicorn + local dono ke liye)
db.init_db()

if __name__ == "__main__":
    db.init_db()
    port = int(os.environ.get("PORT", 5000))
    debug_mode = os.environ.get("FLASK_DEBUG", "true").lower() == "true"
    app.run(debug=debug_mode, host="0.0.0.0", port=port)