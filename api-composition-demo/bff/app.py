import os
from typing import Any, Dict

import requests
from flask import Flask, jsonify

app = Flask(__name__)

PROFILE_URL = os.getenv("PROFILE_URL", "http://profile:5000/data")
GRADES_URL = os.getenv("GRADES_URL", "http://grades:5000/data")
SCHEDULE_URL = os.getenv("SCHEDULE_URL", "http://schedule:5000/data")
ALERTS_URL = os.getenv("ALERTS_URL", "http://alerts:5000/data")
PORT = int(os.getenv("PORT", "5000"))


def fetch_json(url: str) -> Dict[str, Any]:
    resp = requests.get(url, timeout=10)
    resp.raise_for_status()
    return resp.json()


@app.get("/student-dashboard")
def student_dashboard():
    profile = fetch_json(PROFILE_URL)
    grades = fetch_json(GRADES_URL)
    schedule = fetch_json(SCHEDULE_URL)
    alerts = fetch_json(ALERTS_URL)

    today = schedule.get("today", [])
    next_class = today[0] if today else None

    dashboard = {
        "assembledBy": "student-dashboard-bff",
        "sources": ["profile", "grades", "schedule", "alerts"],
        "profile": profile,
        "grades": grades,
        "schedule": schedule,
        "alerts": alerts,
        "summary": {
            "student": profile.get("name"),
            "program": profile.get("program"),
            "gradeCount": len(grades.get("grades", [])),
            "alertCount": len(alerts.get("alerts", [])),
            "nextClass": next_class,
        },
    }
    return jsonify(dashboard)


@app.get("/health")
def health():
    return jsonify({"status": "ok", "service": "student-dashboard-bff"})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=PORT)