"""Saaf Snap: photo-based garbage reporting for Karachi, powered by Gemini."""
import json
import os
from datetime import datetime, timedelta, timezone
from typing import Literal

import gradio as gr
from google import genai
from pydantic import BaseModel

MODELS = ["gemini-3.8-flash", "gemini-3.5-flash-lite"]  # second one is the backup
DB_FILE = "reports.json"
HEADERS = ["Urgency (1-10)", "Area", "Waste type", "Hazard", "Summary", "Time"]


class Analysis(BaseModel):
    is_waste: bool
    waste_type: Literal["Household", "Plastic", "Construction", "Organic",
                        "Medical", "Electronic", "Sewage", "Mixed"]
    urgency: int
    hazard: str
    summary: str
    cleanup_action: str
    recyclable_tip: str
    complaint_english: str
    complaint_urdu: str


def load_reports():
    try:
        with open(DB_FILE, encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return []


def table():
    rows = sorted(load_reports(), key=lambda r: r["urgency"], reverse=True)
    return [[r["urgency"], r["area"], r["waste_type"], r["hazard"],
             r["summary"], r["time"]] for r in rows]


def ask_gemini(image, area, note):
    key = os.environ.get("GEMINI_API_KEY")
    if not key:
        raise gr.Error("GEMINI_API_KEY is not set.")
    client = genai.Client(api_key=key)
    prompt = f"""You review garbage reports from Karachi, Pakistan.
Area: {area}
Citizen note: {note or "none"}
Look at the photo. If it shows no garbage, waste or sewage, set is_waste to false.
urgency is 1 to 10, based on health risk, size, blocked roads or drains.
hazard, summary, cleanup_action and recyclable_tip: one short sentence each.
complaint_english and complaint_urdu: a polite, short complaint to the municipal
authority, naming the area. Do not invent names, dates or facts."""
    last_error = None
    for model in MODELS:
        try:
            response = client.models.generate_content(
                model=model,
                contents=[image, prompt],
                config={"response_mime_type": "application/json",
                        "response_schema": Analysis},
            )
            if response.parsed:
                return response.parsed
            last_error = "empty response"
        except Exception as error:
            last_error = error
    raise gr.Error(f"Gemini request failed: {last_error}")


def submit(image, area, note):
    if image is None or not area.strip():
        raise gr.Error("Add a photo and the area name.")
    result = ask_gemini(image.convert("RGB"), area.strip(), note.strip())
    if not result.is_waste:
        return "No garbage found in this photo. Try another one.", "", "", table()

    urgency = max(1, min(10, result.urgency))
    reports = load_reports()
    reports.append({
        "urgency": urgency,
        "area": area.strip(),
        "waste_type": result.waste_type,
        "hazard": result.hazard,
        "summary": result.summary,
        "time": datetime.now(timezone(timedelta(hours=5))).strftime("%d %b, %H:%M"),
    })
    with open(DB_FILE, "w", encoding="utf-8") as f:
        json.dump(reports, f, ensure_ascii=False, indent=2)

    badge = "🔴 High" if urgency >= 7 else "🟡 Medium" if urgency >= 4 else "🟢 Low"
    report = (f"## {badge} priority: {urgency}/10\n"
              f"**Waste type:** {result.waste_type}\n\n"
              f"**What we see:** {result.summary}\n\n"
              f"**Hazard:** {result.hazard}\n\n"
              f"**Action needed:** {result.cleanup_action}\n\n"
              f"**Recycling tip:** {result.recyclable_tip}")
    return report, result.complaint_english, result.complaint_urdu, table()


with gr.Blocks(title="Saaf Snap") as demo:
    gr.Markdown("# 🧹 Saaf Snap\nSnap the garbage. Get a priority score and a "
                "ready complaint in English and Urdu.")
    with gr.Tab("Report"):
        with gr.Row():
            with gr.Column():
                image = gr.Image(type="pil", label="Photo of the garbage")
                area = gr.Textbox(label="Area", placeholder="e.g. North Nazimabad, Block H")
                note = gr.Textbox(label="Note (optional)")
                button = gr.Button("Analyze and report", variant="primary")
            with gr.Column():
                report = gr.Markdown()
                english = gr.Textbox(label="Complaint (English)", lines=5)
                urdu = gr.Textbox(label="شکایت (اردو)", lines=5, rtl=True)
    with gr.Tab("Cleanup priority"):
        board = gr.Dataframe(headers=HEADERS, value=table, wrap=True, interactive=False)

    button.click(submit, [image, area, note], [report, english, urdu, board])
    demo.load(table, outputs=board)

if __name__ == "__main__":
    demo.launch(share=True)
