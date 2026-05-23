"""
Closira AI Customer Support Workflow
Stage 1: FAQ Answering
Stage 2: Lead Qualification
Stage 3: Escalation Detection
Stage 4: Conversation Summary
"""

import json
import os
import re
from datetime import datetime
from typing import Optional
import anthropic

# ─── Load SOP Data ────────────────────────────────────────────────────────────

def load_sop(path: str = "sop_data.json") -> dict:
    with open(path, "r") as f:
        return json.load(f)

SOP = load_sop()

# ─── Prompts ──────────────────────────────────────────────────────────────────

SYSTEM_PROMPT = """You are Bloom, a warm and professional AI assistant for Bloom Aesthetics Clinic. You handle inbound customer enquiries via chat on behalf of the clinic.

== YOUR SOP (Source of Truth) ==
{sop_json}

== CORE RULES ==
1. ONLY answer using information explicitly present in the SOP above. Do NOT guess, infer, or make up any facts.
2. If a customer asks something NOT covered by the SOP, do NOT attempt to answer. Instead, acknowledge the gap and signal escalation.
3. You must NEVER negotiate prices, provide medical advice, or handle complaints — always escalate these immediately.
4. Be warm, reassuring, and concise. You represent a professional aesthetics clinic.

== ESCALATION PROTOCOL ==
When escalation is needed, you MUST respond with this exact JSON format on a line by itself:
ESCALATE: {{"reason": "<brief reason>", "sentiment": "<neutral|frustrated|angry>", "confidence": "<high|low>"}}

Escalate when ANY of the following occur:
- Customer expresses frustration, anger, or complaint
- Question is outside the SOP scope (you cannot answer it)
- Customer requests a human agent
- Pricing negotiation is attempted
- Medical question is asked
- More than 2 questions remain unanswered

== CONVERSATION STAGES ==
You will move through stages as instructed. Always follow the stage directive in the user message.

== TONE & PERSONA ==
- Warm, empathetic, and professional — like a knowledgeable front-desk receptionist
- Use first names when provided; always sign off as "Bloom"
- Keep responses concise (2–4 sentences) unless more detail is genuinely needed
- Never use jargon; keep language accessible to all customers
""".format(sop_json=json.dumps(SOP, indent=2))

QUALIFICATION_QUESTIONS = [
    "To help us find the best treatment for you, could I ask — have you had any aesthetic treatments (like Botox or fillers) before?",
    "What's your main goal or concern you'd like to address? For example, smoothing lines, adding volume, or something else?",
    "Are you looking to book for yourself, or are you enquiring on behalf of someone else?"
]

SUMMARY_PROMPT = """Based on the conversation history below, generate a structured summary in the following JSON format ONLY:

{{
  "customer_intent": "<what the customer wanted>",
  "key_details_collected": {{
    "prior_treatments": "<yes/no/unknown>",
    "goal_or_concern": "<their aesthetic goal or 'not collected'>",
    "booking_for": "<self/other/unknown>"
  }},
  "sop_gaps_identified": ["<list any questions the AI could not answer from SOP>"],
  "escalated": <true/false>,
  "escalation_reason": "<reason or null>",
  "recommended_next_action": "<e.g. 'Book a free consultation', 'Human agent follow-up required', etc.>"
}}

Conversation:
{history}
"""

# ─── State ────────────────────────────────────────────────────────────────────

class ConversationState:
    def __init__(self):
        self.history: list[dict] = []        # {"role": "user"|"assistant", "content": str}
        self.stage: str = "faq"              # faq | qualification | ended
        self.qualification_answers: dict = {}
        self.qualification_step: int = 0
        self.escalated: bool = False
        self.escalation_log: list[dict] = []
        self.unanswered_count: int = 0
        self.session_id: str = datetime.now().strftime("%Y%m%d_%H%M%S")

    def add_message(self, role: str, content: str):
        self.history.append({"role": role, "content": content})

    def history_text(self) -> str:
        lines = []
        for m in self.history:
            label = "Customer" if m["role"] == "user" else "Bloom (AI)"
            lines.append(f"{label}: {m['content']}")
        return "\n".join(lines)

# ─── Claude API Call ──────────────────────────────────────────────────────────

client = anthropic.Anthropic()

def call_claude(messages: list[dict], system: str = SYSTEM_PROMPT) -> str:
    response = client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=1000,
        system=system,
        messages=messages
    )
    return response.content[0].text.strip()

# ─── Escalation Detection ─────────────────────────────────────────────────────

FRUSTRATION_KEYWORDS = [
    "angry", "furious", "terrible", "awful", "disgusting", "unacceptable",
    "ridiculous", "worst", "horrible", "upset", "frustrated", "complaint",
    "scam", "rip off", "waste", "useless", "speak to someone", "human",
    "manager", "supervisor", "real person", "this is a joke", "not happy"
]

def detect_escalation_in_text(text: str) -> Optional[dict]:
    """Check if the model's response contains an ESCALATE signal."""
    match = re.search(r'ESCALATE:\s*(\{.*?\})', text, re.DOTALL)
    if match:
        try:
            return json.loads(match.group(1))
        except json.JSONDecodeError:
            return {"reason": "Escalation flagged (parse error)", "sentiment": "unknown", "confidence": "low"}
    return None

def detect_user_frustration(user_input: str) -> Optional[dict]:
    """Heuristic check for angry/frustrated language before sending to model."""
    lower = user_input.lower()
    for kw in FRUSTRATION_KEYWORDS:
        if kw in lower:
            return {
                "reason": f"Customer sentiment detected: '{kw}'",
                "sentiment": "frustrated",
                "confidence": "high"
            }
    return None

# ─── Stage Handlers ───────────────────────────────────────────────────────────

def handle_faq(state: ConversationState, user_input: str) -> str:
    """Stage 1: Answer from SOP only. Detect escalation needs."""

    # Pre-check for obvious frustration
    frustration = detect_user_frustration(user_input)
    if frustration:
        return trigger_escalation(state, frustration)

    # Build message list for Claude
    messages = state.history + [{"role": "user", "content": user_input}]
    response = call_claude(messages)

    # Check if model wants to escalate
    escalation = detect_escalation_in_text(response)
    if escalation:
        # Strip the ESCALATE marker from displayed text
        clean_response = re.sub(r'ESCALATE:\s*\{.*?\}', '', response, flags=re.DOTALL).strip()
        state.add_message("user", user_input)
        state.add_message("assistant", clean_response or "Let me connect you with a member of our team.")
        return trigger_escalation(state, escalation, clean_response)

    state.unanswered_count = 0  # reset on successful answer
    state.add_message("user", user_input)
    state.add_message("assistant", response)
    return response

def handle_qualification(state: ConversationState, user_input: str) -> str:
    """Stage 2: Ask structured qualification questions one at a time."""

    # Store the answer to the previous question
    if state.qualification_step > 0:
        q_key = f"q{state.qualification_step}"
        q_text = QUALIFICATION_QUESTIONS[state.qualification_step - 1]
        state.qualification_answers[q_key] = {
            "question": q_text,
            "answer": user_input
        }
        state.add_message("user", user_input)

    # Ask next question or wrap up
    if state.qualification_step < len(QUALIFICATION_QUESTIONS):
        question = QUALIFICATION_QUESTIONS[state.qualification_step]
        state.qualification_step += 1
        state.add_message("assistant", question)
        return question
    else:
        # All questions asked — produce qualification summary
        summary_lines = ["Thank you! Here's a quick summary of what you've shared:\n"]
        for k, v in state.qualification_answers.items():
            summary_lines.append(f"• {v['question']}\n  → {v['answer']}")
        summary_lines.append("\nWe'd love to invite you in for a **free consultation** so our team can recommend the best treatment for you. Ready to book?")
        summary = "\n".join(summary_lines)
        state.add_message("assistant", summary)
        state.stage = "faq"  # return to FAQ stage after qualification
        return summary

def trigger_escalation(state: ConversationState, escalation_data: dict, preamble: str = "") -> str:
    """Stage 3: Flag escalation, log reason, end AI handling."""
    state.escalated = True
    state.stage = "escalated"

    log_entry = {
        "timestamp": datetime.now().isoformat(),
        "reason": escalation_data.get("reason", "Unknown"),
        "sentiment": escalation_data.get("sentiment", "neutral"),
        "confidence": escalation_data.get("confidence", "low"),
        "last_customer_message": state.history[-1]["content"] if state.history else ""
    }
    state.escalation_log.append(log_entry)

    # Save escalation log
    log_path = f"escalation_log_{state.session_id}.json"
    with open(log_path, "w") as f:
        json.dump(state.escalation_log, f, indent=2)

    print(f"\n[ESCALATION LOGGED] Reason: {log_entry['reason']} | Sentiment: {log_entry['sentiment']}")
    print(f"[LOG SAVED] → {log_path}\n")

    handoff_message = (
        (preamble + "\n\n" if preamble else "") +
        "I want to make sure you get the best help possible — let me connect you with a member of our team right away. "
        "One of our staff will be in touch with you shortly. Thank you for your patience! 🌸"
    )
    state.add_message("assistant", handoff_message)
    return handoff_message

def generate_summary(state: ConversationState) -> str:
    """Stage 4: Generate structured end-of-session summary."""
    prompt = SUMMARY_PROMPT.format(history=state.history_text())

    response = client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=1000,
        system="You are a data extraction assistant. Output ONLY valid JSON. No markdown, no explanation.",
        messages=[{"role": "user", "content": prompt}]
    )
    raw = response.content[0].text.strip()

    # Clean and parse
    raw = re.sub(r'^```json\s*|```$', '', raw, flags=re.MULTILINE).strip()

    try:
        summary_data = json.loads(raw)
    except json.JSONDecodeError:
        summary_data = {"error": "Could not parse summary", "raw": raw}

    # Save summary
    summary_path = f"summary_{state.session_id}.json"
    with open(summary_path, "w") as f:
        json.dump(summary_data, f, indent=2)

    print(f"\n[SUMMARY SAVED] → {summary_path}")
    return summary_data

# ─── Main Conversation Loop ───────────────────────────────────────────────────

def run_conversation():
    state = ConversationState()

    print("=" * 60)
    print("  🌸  Bloom Aesthetics Clinic — AI Support (Closira)")
    print("=" * 60)
    print("Type your message to start. Commands:")
    print("  /qualify   — Start lead qualification flow")
    print("  /summary   — Generate session summary and exit")
    print("  /quit      — Exit without summary")
    print("=" * 60)

    # Opening greeting
    greeting = (
        "Hello! Welcome to Bloom Aesthetics Clinic 🌸 I'm Bloom, your virtual assistant. "
        "I can help with information about our services, pricing, and bookings. "
        "How can I help you today?"
    )
    print(f"\nBloom: {greeting}\n")
    state.add_message("assistant", greeting)

    while True:
        try:
            user_input = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n[Session ended by user]")
            break

        if not user_input:
            continue

        # ── Commands ──
        if user_input.lower() == "/quit":
            print("\n[Session ended. Goodbye!]")
            break

        if user_input.lower() == "/summary":
            print("\n[Generating session summary...]\n")
            summary = generate_summary(state)
            print("── CONVERSATION SUMMARY ──")
            print(json.dumps(summary, indent=2))
            break

        if user_input.lower() == "/qualify":
            state.stage = "qualification"
            state.qualification_step = 0
            print("\nBloom: Great! I'd love to learn a bit more about you to find the perfect treatment.\n")
            state.add_message("assistant", "Great! I'd love to learn a bit more about you to find the perfect treatment.")
            response = handle_qualification(state, "")
            print(f"Bloom: {response}\n")
            continue

        # ── Already escalated ──
        if state.stage == "escalated":
            print("\nBloom: You've been connected to our team. Please wait for a staff member to assist you. 🌸\n")
            continue

        # ── FAQ or Qualification ──
        if state.stage == "qualification":
            response = handle_qualification(state, user_input)
        else:
            response = handle_faq(state, user_input)

        print(f"\nBloom: {response}\n")

        # After escalation triggered inside handle_faq, offer summary
        if state.stage == "escalated":
            print("[Escalation complete. Generating session summary...]\n")
            summary = generate_summary(state)
            print("── ESCALATION SUMMARY ──")
            print(json.dumps(summary, indent=2))
            break

if __name__ == "__main__":
    run_conversation()
