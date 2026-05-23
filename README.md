# Closira AI Customer Support Workflow

> An AI-powered customer support agent for **Bloom Aesthetics Clinic**, built for the Closira AI Engineering Intern assignment.

---

## Overview

This project implements a four-stage AI workflow using the **Anthropic Claude API**:

| Stage | What it does |
|---|---|
| 1 — FAQ Answering | Answers inbound customer questions strictly from the SOP data file |
| 2 — Lead Qualification | Asks 3 structured questions and collects responses |
| 3 — Escalation Detection | Detects complaints, out-of-scope questions, low confidence, and angry sentiment |
| 4 — Conversation Summary | Generates a structured JSON summary at session end |

---

## Project Structure

```
closira/
├── main.py                  # Main CLI workflow (run this to chat)
├── test_scenarios.py        # Automated test runner for all 5 scenarios
├── sop_data.json            # SOP data for Bloom Aesthetics Clinic
├── prompt_design.md         # Full prompt design document
├── requirements.txt         # Python dependencies
├── README.md                # This file
└── test_transcripts/        # Auto-generated test transcripts (after running tests)
    ├── 01_in_sop_question.md
    ├── 02_out_of_scope.md
    ├── 03_escalation_complaint.md
    ├── 04_lead_qualification.md
    └── 05_conversation_summary.md
```

---

## Setup

### 1. Prerequisites
- Python 3.9+
- An [Anthropic API key](https://console.anthropic.com/)

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Set your API key

```bash
export ANTHROPIC_API_KEY="your-api-key-here"
```

Or create a `.env` file and use `python-dotenv` (optional).

---

## Running the Workflow

### Interactive Mode (CLI Chat)

```bash
python main.py
```

You'll be greeted by Bloom and can type messages. Available commands during chat:

| Command | Action |
|---|---|
| `/qualify` | Trigger lead qualification flow |
| `/summary` | Generate session summary and exit |
| `/quit` | Exit without summary |

### Running All Test Scenarios

```bash
python test_scenarios.py
```

This runs all 5 required test scenarios automatically against the live API and saves transcripts to `test_transcripts/`.

---

## SOP Data

The AI operates strictly from `sop_data.json`. It contains:

- **Business:** Bloom Aesthetics Clinic
- **Hours:** Mon–Sat, 9 AM–7 PM
- **Services:** Botox (from £200), Fillers (from £250), Consultations (free)
- **Booking:** Via WhatsApp or website; 24-hour cancellation policy
- **Escalation triggers:** Complaints, medical questions, pricing negotiation, >2 unanswered questions

---

## Expected Behaviours

| Scenario | What the AI does |
|---|---|
| In-SOP question | Answers accurately from SOP (e.g., Botox price, hours) |
| Out-of-scope question | Acknowledges the gap, does NOT guess, escalates |
| Angry customer / complaint | Detects sentiment via heuristic + model signal, escalates with logged reason |
| Lead qualification | Asks 3 structured questions one at a time, produces a qualification summary |
| Session end | Generates structured JSON summary: intent, details, gaps, next action |

---

## Escalation Logging

When escalation is triggered, a JSON log file is saved:
```
escalation_log_<session_id>.json
```

Example log entry:
```json
{
  "timestamp": "2024-01-15T14:23:01",
  "reason": "Customer complaint about treatment outcome",
  "sentiment": "frustrated",
  "confidence": "high",
  "last_customer_message": "..."
}
```

---

## Session Summaries

At the end of each session (or on escalation), a summary is saved:
```
summary_<session_id>.json
```

Example:
```json
{
  "customer_intent": "Enquire about filler treatments and pricing",
  "key_details_collected": {
    "prior_treatments": "no",
    "goal_or_concern": "lip and cheek volume",
    "booking_for": "self"
  },
  "sop_gaps_identified": [],
  "escalated": false,
  "escalation_reason": null,
  "recommended_next_action": "Book a free consultation"
}
```

---

## Design Decisions & Trade-offs

See **`prompt_design.md`** for the full breakdown. Key points:

- **SOP grounding:** Full SOP injected into system prompt; model instructed to answer only from it
- **Two-layer escalation:** Heuristic keyword detection + model-signalled structured output (`ESCALATE: {...}`)
- **Separate summary call:** Summary uses a different system prompt to ensure clean JSON output
- **Persona:** Named "Bloom" to align with the brand; warm-but-concise tone matching an aesthetics clinic receptionist

### Known Limitations
- Full SOP in prompt increases token cost (RAG would be more scalable)
- No persistent session storage (conversations are lost on restart)
- English-only support
- Heuristic frustration detection may miss subtle negative sentiment (model detection is the backstop)

---

## Dependencies

```
anthropic>=0.40.0
```

---

## Model Used

`claude-sonnet-4-20250514` — Anthropic Claude Sonnet 4, used for all stages including FAQ, escalation detection, and summary generation.
