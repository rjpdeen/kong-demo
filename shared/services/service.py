import os
from flask import Flask, jsonify, request
import requests

app = Flask(__name__)
SERVICE_TYPE = os.getenv("SERVICE_TYPE", "simple")
PORT = int(os.getenv("PORT", "5000"))


def sample_data(service_type: str):
    if service_type == "simple-backend":
        return {
            "items": [
                {"id": "p-100", "name": "Notebook", "price": 3.95},
                {"id": "p-200", "name": "Pen", "price": 1.45},
            ]
        }
    if service_type == "profile":
        return {"studentId": "s-100", "name": "Ava Jansen", "program": "Informatica"}
    if service_type == "grades":
        return {"studentId": "s-100", "grades": [{"course": "APIs", "grade": 7.8}, {"course": "Cloud", "grade": 8.1}]}
    if service_type == "schedule":
        return {"studentId": "s-100", "today": [{"course": "Integratiepatronen", "time": "10:00"}, {"course": "Security", "time": "13:00"}]}
    if service_type == "alerts":
        return {"studentId": "s-100", "alerts": ["Opdracht API Gateway morgen inleveren"]}
    return {"service": service_type}


@app.get("/health")
def health():
    return jsonify({"status": "ok", "service": SERVICE_TYPE})


@app.get("/data")
def data():
    payload = sample_data(SERVICE_TYPE)
    payload["servedBy"] = SERVICE_TYPE
    payload["receivedHeaders"] = {
        "X-Channel": request.headers.get("X-Channel"),
        "X-Student-Demo": request.headers.get("X-Student-Demo"),
    }
    payload["receivedQuery"] = dict(request.args)
    return jsonify(payload)


@app.get("/student-dashboard")
def student_dashboard():
    if SERVICE_TYPE != "bff":
        return jsonify({"error": "not a BFF service"}), 400

    base_urls = {
        "profile": os.getenv("PROFILE_URL", "http://profile:5000/data"),
        "grades": os.getenv("GRADES_URL", "http://grades:5000/data"),
        "schedule": os.getenv("SCHEDULE_URL", "http://schedule:5000/data"),
        "alerts": os.getenv("ALERTS_URL", "http://alerts:5000/data"),
    }

    result = {"assembledBy": "student-dashboard-bff", "sources": []}
    for name, url in base_urls.items():
        r = requests.get(url, timeout=3)
        r.raise_for_status()
        result[name] = r.json()
        result["sources"].append(name)

    result["summary"] = {
        "student": result["profile"]["name"],
        "program": result["profile"]["program"],
        "gradeCount": len(result["grades"]["grades"]),
        "alertCount": len(result["alerts"]["alerts"]),
        "nextClass": result["schedule"]["today"][0],
    }
    return jsonify(result)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=PORT)
