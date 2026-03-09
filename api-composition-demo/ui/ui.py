import json
import os
from typing import Any, Dict, Tuple

import gradio as gr
import requests


BASE_URL = os.getenv("DEMO_BASE_URL", "http://kong:8000")

SCENARIOS: Dict[str, Dict[str, str]] = {
    "Simple Profile via Kong": {
        "url": f"{BASE_URL}/simple/profile",
        "type": "simple-demo",
        "description": (
            "Eenvoudige demo via Kong Gateway met request- en response-transformatie. "
            "Dit is de compacte vervanging van de oorspronkelijke demo1."
        ),
    },
    "Profile via Kong": {
        "url": f"{BASE_URL}/profile",
        "type": "simple",
        "description": "Eenvoudige service-call via Kong Gateway naar de profile-service.",
    },
    "Grades via Kong": {
        "url": f"{BASE_URL}/grades",
        "type": "simple",
        "description": "Eenvoudige service-call via Kong Gateway naar de grades-service.",
    },
    "Schedule via Kong": {
        "url": f"{BASE_URL}/schedule",
        "type": "simple",
        "description": "Eenvoudige service-call via Kong Gateway naar de schedule-service.",
    },
    "Alerts via Kong": {
        "url": f"{BASE_URL}/alerts",
        "type": "simple",
        "description": "Eenvoudige service-call via Kong Gateway naar de alerts-service.",
    },
    "Student dashboard": {
        "url": f"{BASE_URL}/complex-kong/student-dashboard",
        "type": "dashboard",
        "description": (
            "Samengestelde dashboard-call via Kong. "
            "Achterliggend is dit óf Kong-only compositie óf Kong + BFF."
        ),
    },
}


def safe_json(response: requests.Response) -> Any:
    try:
        return response.json()
    except Exception:
        return {"raw_text": response.text}


def filter_headers(headers: Dict[str, str]) -> Dict[str, str]:
    result = {}
    for key, value in headers.items():
        kl = key.lower()
        if kl.startswith("x-") or kl in ("content-type", "server"):
            result[key] = value
    return result


def detect_variant(response_headers: Dict[str, str], scenario_type: str) -> str:
    scenario = response_headers.get("X-Kong-Scenario", "")
    gateway_demo = response_headers.get("X-Gateway-Demo", "")
    kong_variant = response_headers.get("X-Kong-Variant", "")

    if scenario == "demo2-kong-only":
        return "Kong-only"
    if scenario == "demo2-with-bff":
        return "Kong + BFF"
    if gateway_demo == "kong-simple" and kong_variant == "kong-only":
        return "Kong-only"
    if gateway_demo == "kong-simple" and kong_variant == "kong-with-bff":
        return "Kong + BFF"
    if scenario_type in ("simple", "simple-demo"):
        return "Basisservice / niet expliciet aangegeven"
    return "Onbekend"


def render_summary(
    scenario_name: str,
    payload: Any,
    status_code: int,
    response_headers: Dict[str, str],
) -> str:
    meta = SCENARIOS[scenario_name]
    scenario_type = meta["type"]
    variant = detect_variant(response_headers, scenario_type)

    lines = [
        f"# {scenario_name}",
        "",
        meta["description"],
        "",
        f"**HTTP-status:** `{status_code}`",
        f"**Actieve variant:** `{variant}`",
    ]

    if not isinstance(payload, dict):
        lines.append("")
        lines.append("Geen JSON-object ontvangen.")
        return "\n".join(lines)

    if scenario_type == "simple-demo":
        lines.append("**Doel:** routing + request-transformatie + response-transformatie")
        lines.append(f"**Naam:** {payload.get('name', '-')}")
        lines.append(f"**Opleiding:** {payload.get('program', '-')}")
        lines.append("")
        lines.append("**Wat je hier laat zien:**")
        lines.append("- Kong routeert naar één backendservice")
        lines.append("- Kong voegt request headers/query toe")
        lines.append("- Kong verrijkt ook de response met headers")

    elif scenario_type == "simple":
        if "name" in payload:
            lines.append(f"**Naam:** {payload.get('name', '-')}")
        if "program" in payload:
            lines.append(f"**Opleiding:** {payload.get('program', '-')}")
        if isinstance(payload.get("grades"), list):
            lines.append(f"**Aantal cijfers:** {len(payload['grades'])}")
        if isinstance(payload.get("alerts"), list):
            lines.append(f"**Aantal alerts:** {len(payload['alerts'])}")
        if isinstance(payload.get("today"), list):
            lines.append(f"**Lessen vandaag:** {len(payload['today'])}")

    elif scenario_type == "dashboard":
        assembled_by = payload.get("assembledBy")
        if assembled_by:
            lines.append(f"**Assembled by:** `{assembled_by}`")

        profile = payload.get("profile", {}) or {}
        summary = payload.get("summary", {}) or {}
        grades = payload.get("grades", {}) or {}
        alerts = payload.get("alerts", {}) or {}
        schedule = payload.get("schedule", {}) or {}

        student = summary.get("student") or profile.get("name")
        program = summary.get("program") or profile.get("program")
        grade_count = summary.get("gradeCount")
        alert_count = summary.get("alertCount")
        next_class = summary.get("nextClass")

        if student:
            lines.append(f"**Student:** {student}")
        if program:
            lines.append(f"**Opleiding:** {program}")

        if grade_count is None and isinstance(grades.get("grades"), list):
            grade_count = len(grades["grades"])
        if alert_count is None and isinstance(alerts.get("alerts"), list):
            alert_count = len(alerts["alerts"])

        if grade_count is not None:
            lines.append(f"**Aantal cijfers:** {grade_count}")
        if alert_count is not None:
            lines.append(f"**Aantal alerts:** {alert_count}")

        if not next_class and isinstance(schedule.get("today"), list) and schedule["today"]:
            next_class = schedule["today"][0]

        if isinstance(next_class, dict):
            lines.append(
                f"**Volgende les:** {next_class.get('course', '-')} om {next_class.get('time', '-')}"
            )

        sources = payload.get("sources")
        if isinstance(sources, list):
            lines.append(f"**Bronservices:** {', '.join(sources)}")

    return "\n".join(lines)


def call_scenario(scenario_name: str) -> Tuple[str, Any, str, str]:
    scenario = SCENARIOS[scenario_name]
    url = scenario["url"]

    try:
        response = requests.get(url, timeout=10)
        payload = safe_json(response)
        filtered_headers = filter_headers(dict(response.headers))

        summary = render_summary(
            scenario_name=scenario_name,
            payload=payload,
            status_code=response.status_code,
            response_headers=dict(response.headers),
        )

        request_info = {
            "method": "GET",
            "url": url,
            "scenario": scenario_name,
        }

        return (
            summary,
            payload,
            json.dumps(request_info, indent=2, ensure_ascii=False),
            json.dumps(filtered_headers, indent=2, ensure_ascii=False),
        )

    except Exception as e:
        error_payload = {"error": str(e)}
        request_info = {
            "method": "GET",
            "url": url,
            "scenario": scenario_name,
        }
        summary = "\n".join(
            [
                f"# {scenario_name}",
                "",
                scenario["description"],
                "",
                "**HTTP-status:** `n.v.t.`",
                "",
                f"Fout bij uitvoeren van request: `{e}`",
            ]
        )
        return (
            summary,
            error_payload,
            json.dumps(request_info, indent=2, ensure_ascii=False),
            json.dumps({}, indent=2, ensure_ascii=False),
        )


with gr.Blocks(title="API Composition Demo Console") as demo:
    gr.Markdown(
        """
# API Composition Demo Console

Met deze UI kun je dezelfde frontend gebruiken voor twee varianten:

- **Kong-only**
- **Kong + BFF**

Je start steeds maar **één variant tegelijk**.  
De UI blijft hetzelfde en leest uit de response af welke variant actief is.
"""
    )

    with gr.Row():
        with gr.Column(scale=1):
            scenario = gr.Dropdown(
                choices=list(SCENARIOS.keys()),
                value="Student dashboard",
                label="Scenario",
            )
            run_btn = gr.Button("Verstuur request", variant="primary")

        with gr.Column(scale=2):
            summary_md = gr.Markdown()

    with gr.Row():
        with gr.Column(scale=2):
            json_view = gr.JSON(label="Response JSON")
        with gr.Column(scale=1):
            request_box = gr.Code(label="Request", language="json")
            headers_box = gr.Code(label="Response headers", language="json")

    run_btn.click(
        fn=call_scenario,
        inputs=[scenario],
        outputs=[summary_md, json_view, request_box, headers_box],
    )

demo.launch(server_name="0.0.0.0", server_port=7860)