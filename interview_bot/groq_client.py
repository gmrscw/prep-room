"""Thin wrapper around the Groq API (Llama 3.3 70B) for the Interview Prep Bot."""
import os
import json
from groq import Groq

MODEL = "openai/gpt-oss-120b"

_client = None


def get_client():
    global _client
    if _client is None:
        api_key = os.environ.get("GROQ_API_KEY")
        if not api_key:
            raise RuntimeError(
                "GROQ_API_KEY not set. Export it before running the app, e.g.\n"
                "  export GROQ_API_KEY=your_key_here"
            )
        _client = Groq(api_key=api_key)
    return _client


def _chat(system_prompt, user_prompt, json_mode=True, temperature=0.7):
    client = get_client()
    kwargs = dict(
        model=MODEL,
        temperature=temperature,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
    )
    if json_mode:
        kwargs["response_format"] = {"type": "json_object"}
    resp = client.chat.completions.create(**kwargs)
    return resp.choices[0].message.content


def generate_question(role, level, mode, resume_snippets, history):
    """Generate the next interview question given context so far."""
    system_prompt = (
        "You are a senior technical interviewer conducting a mock interview. "
        "Ask exactly ONE question at a time, tailored to the candidate's target "
        "role, seniority level, and interview mode (technical / behavioral / dsa). "
        "Use the candidate's resume context to ask specific, personalized "
        "questions when relevant instead of generic ones. Do not repeat a "
        "question already asked. Respond ONLY as JSON: "
        '{"question": "...", "category": "technical|behavioral|dsa"}'
    )
    history_text = "\n".join(
        f"Q{i+1}: {h['question']}\nA{i+1}: {h.get('answer') or '(not yet answered)'}"
        for i, h in enumerate(history)
    ) or "(no questions asked yet — this is the first question)"

    user_prompt = f"""
Target role: {role}
Seniority level: {level}
Interview mode: {mode}
Resume context: {resume_snippets or "(no resume provided)"}

Interview so far:
{history_text}

Generate the next interview question.
"""
    raw = _chat(system_prompt, user_prompt)
    try:
        data = json.loads(raw)
        return data.get("question", "").strip()
    except (json.JSONDecodeError, AttributeError):
        return raw.strip()


def evaluate_answer(question, answer, role, level):
    """Score and give feedback on a single answer."""
    system_prompt = (
        "You are a strict but fair interview evaluator. Score the candidate's "
        "answer to a single interview question from 0-10. For behavioral "
        "questions, check STAR structure (Situation, Task, Action, Result). "
        "For technical/DSA questions, check correctness, clarity, and depth. "
        'Respond ONLY as JSON: {"score": <0-10 number>, "strengths": "...", '
        '"improvements": "...", "verdict": "short one-line verdict"}'
    )
    user_prompt = f"""
Target role: {role}
Seniority level: {level}
Question: {question}
Candidate's answer: {answer}

Evaluate this answer.
"""
    raw = _chat(system_prompt, user_prompt, temperature=0.3)
    try:
        return json.loads(raw)
    except (json.JSONDecodeError, TypeError):
        return {
            "score": 5,
            "strengths": "",
            "improvements": "",
            "verdict": raw[:200] if raw else "Could not parse evaluation.",
        }


def generate_final_report(role, level, exchanges):
    """Summarize an entire mock interview into an overall verdict."""
    system_prompt = (
        "You are an interview panel lead writing a final hiring-round summary. "
        "Look at every question, answer, and per-answer score from the mock "
        "interview and produce an overall assessment. "
        'Respond ONLY as JSON: {"overall_score": <0-10 number>, '
        '"verdict": "READY|NEEDS PREP|NOT READY", "summary": "2-4 sentence summary", '
        '"top_strength": "...", "top_improvement": "..."}'
    )
    transcript = "\n\n".join(
        f"Q: {e['question']}\nA: {e.get('answer') or '(skipped)'}\nScore: {e.get('score')}"
        for e in exchanges
    )
    user_prompt = f"""
Target role: {role}
Seniority level: {level}

Full transcript:
{transcript}

Write the final assessment.
"""
    raw = _chat(system_prompt, user_prompt, temperature=0.4)
    try:
        return json.loads(raw)
    except (json.JSONDecodeError, TypeError):
        return {
            "overall_score": 5,
            "verdict": "NEEDS PREP",
            "summary": raw[:300] if raw else "Could not generate summary.",
            "top_strength": "",
            "top_improvement": "",
        }
