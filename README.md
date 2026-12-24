# Saaf Snap

**CodeStorm Karachi 2026: Saaf Karachi (Waste Management) + Google Gemini API**

## Problem
Garbage piles in Karachi are hard to report and hard to prioritise.

## Solution
Upload a photo and the area name. Gemini identifies the waste type, scores urgency,
flags hazards and drafts a complaint in English and Urdu. A dashboard ranks all
reports so the most urgent spot can be cleaned first.

## Screenshots

### 1. Report a garbage spot
Priority score, hazard, action needed and a complaint in English and Urdu.

![Report with a high priority score and summary cards](1-report.png)

### 2. Cleanup priority dashboard
Reports are ranked with the most urgent first, with live counts of total reports,
high priority spots and areas.

![Reports ranked by urgency](2-priority.png)

### 3. Photos without garbage are rejected
No report or complaint is created.

![No garbage found message](3-no-garbage.png)

*The photos shown are sample test images, not live citizen reports.*

## Built with
Python, Gradio, Google Gemini API

## Run
    pip install -r requirements.txt
    export GEMINI_API_KEY="your-key"      # PowerShell: $env:GEMINI_API_KEY="your-key"
    python app.py

## Limits and next steps
Scores are AI estimates. Complaints are drafts and are not sent automatically.
Next: map view, duplicate detection and sending reports to the authority.
