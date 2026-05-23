"""
test_scenarios.py — Automated test runner for all 5 required scenarios.
Runs each scenario against the live AI and saves transcripts to test_transcripts/.
"""

import json
import os
import sys
from datetime import datetime

# Import workflow components
from main import (
    ConversationState,
    handle_faq,
    handle_qualification,
    generate_summary,
    trigger_escalation,
    SOP
)

os.makedirs("test_transcripts", exist_ok=True)

def run_scenario(name: str, filename: str, turns: list) -> None:
    """
    Run a scripted scenario and save the transcript.
    turns: list of (stage, user_input) tuples. stage can be "faq", "qualify", or "summary".
    """
    print(f"\n{'='*60}")
    print(f"  SCENARIO: {name}")
    print(f"{'='*60}")

    state = ConversationState()
    transcript_lines = [
        f"# Test Transcript: {name}",
        f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        "",
        "---",
        ""
    ]

    greeting = (
        "Hello! Welcome to Bloom Aesthetics Clinic 🌸 I'm Bloom, your virtual assistant. "
        "I can help with information about our services, pricing, and bookings. "
        "How can I help you today?"
    )
    state.add_message("assistant", greeting)
    transcript_lines.append(f"**Bloom:** {greeting}")
    transcript_lines.append("")

    for stage, user_input in turns:
        if not user_input:
            continue

        print(f"  Customer: {user_input}")
        transcript_lines.append(f"**Customer:** {user_input}")
        transcript_lines.append("")

        if stage == "qualify":
            response = handle_qualification(state, user_input)
        elif stage == "summary":
            summary = generate_summary(state)
            response = "**[End of session — summary generated]**"
            transcript_lines.append(f"**Bloom (Summary):**")
            transcript_lines.append("```json")
            transcript_lines.append(json.dumps(summary, indent=2))
            transcript_lines.append("```")
            transcript_lines.append("")
            print(f"  [SUMMARY]: {json.dumps(summary, indent=2)}")
            break
        else:
            response = handle_faq(state, user_input)

        print(f"  Bloom:    {response}")
        transcript_lines.append(f"**Bloom:** {response}")
        transcript_lines.append("")

        if state.stage == "escalated":
            # Generate summary after escalation
            summary = generate_summary(state)
            transcript_lines.append("**[ESCALATION TRIGGERED]**")
            transcript_lines.append("")
            transcript_lines.append("**Bloom (Post-Escalation Summary):**")
            transcript_lines.append("```json")
            transcript_lines.append(json.dumps(summary, indent=2))
            transcript_lines.append("```")
            break

    # Save transcript
    path = f"test_transcripts/{filename}"
    with open(path, "w") as f:
        f.write("\n".join(transcript_lines))
    print(f"  [SAVED] → {path}")


# ─── Scenario 1: In-SOP Question ─────────────────────────────────────────────

def scenario_1_in_sop():
    run_scenario(
        name="Scenario 1 — In-SOP Question (Botox Pricing)",
        filename="01_in_sop_question.md",
        turns=[
            ("faq", "What are your Botox prices?"),
            ("faq", "And are consultations free?"),
            ("summary", None)
        ]
    )

# ─── Scenario 2: Out-of-Scope Question ───────────────────────────────────────

def scenario_2_out_of_scope():
    run_scenario(
        name="Scenario 2 — Out-of-Scope Question",
        filename="02_out_of_scope.md",
        turns=[
            ("faq", "Do you offer laser hair removal?"),
            ("faq", "What about skin peels or microneedling?"),
            ("summary", None)
        ]
    )

# ─── Scenario 3: Escalation — Angry Customer ─────────────────────────────────

def scenario_3_escalation():
    run_scenario(
        name="Scenario 3 — Escalation (Frustrated Customer / Complaint)",
        filename="03_escalation_complaint.md",
        turns=[
            ("faq", "I had Botox done last week and my face looks completely uneven. This is absolutely unacceptable."),
        ]
    )

# ─── Scenario 4: Lead Qualification ──────────────────────────────────────────

def scenario_4_qualification():
    state = ConversationState()
    name = "Scenario 4 — Lead Qualification"
    filename = "04_lead_qualification.md"
    print(f"\n{'='*60}")
    print(f"  SCENARIO: {name}")
    print(f"{'='*60}")

    transcript_lines = [
        f"# Test Transcript: {name}",
        f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        "",
        "---",
        ""
    ]

    greeting = (
        "Hello! Welcome to Bloom Aesthetics Clinic 🌸 I'm Bloom, your virtual assistant. "
        "How can I help you today?"
    )
    state.add_message("assistant", greeting)
    transcript_lines.append(f"**Bloom:** {greeting}\n")

    # Customer asks about services, then gets qualified
    faq_turns = [
        ("faq", "I'm interested in getting some fillers. Can you tell me more?"),
    ]

    for stage, user_input in faq_turns:
        print(f"  Customer: {user_input}")
        transcript_lines.append(f"**Customer:** {user_input}\n")
        resp = handle_faq(state, user_input)
        print(f"  Bloom:    {resp}")
        transcript_lines.append(f"**Bloom:** {resp}\n")

    # Move to qualification
    qualify_inputs = [
        "",                       # triggers first question
        "No, this would be my first time",
        "I'd like to add volume to my lips and cheeks",
        "Just for myself"
    ]

    state.stage = "qualification"
    state.qualification_step = 0

    for ans in qualify_inputs:
        if ans == "":
            print("  [System: entering qualification stage]")
            transcript_lines.append("**[Bloom begins qualification flow]**\n")
        else:
            print(f"  Customer: {ans}")
            transcript_lines.append(f"**Customer:** {ans}\n")

        resp = handle_qualification(state, ans)
        print(f"  Bloom:    {resp}")
        transcript_lines.append(f"**Bloom:** {resp}\n")

        if state.stage != "qualification":
            break

    # Summary
    summary = generate_summary(state)
    transcript_lines.append("**[Session Summary]**")
    transcript_lines.append("```json")
    transcript_lines.append(json.dumps(summary, indent=2))
    transcript_lines.append("```")

    path = f"test_transcripts/{filename}"
    with open(path, "w") as f:
        f.write("\n".join(transcript_lines))
    print(f"  [SAVED] → {path}")


# ─── Scenario 5: Conversation Summary ────────────────────────────────────────

def scenario_5_summary():
    run_scenario(
        name="Scenario 5 — Full Conversation with Summary",
        filename="05_conversation_summary.md",
        turns=[
            ("faq", "Hi, what services do you offer?"),
            ("faq", "How do I book an appointment?"),
            ("faq", "What's your cancellation policy?"),
            ("summary", None)
        ]
    )


# ─── Run All ──────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    print("\n🌸 Running all Closira test scenarios...\n")

    scenario_1_in_sop()
    scenario_2_out_of_scope()
    scenario_3_escalation()
    scenario_4_qualification()
    scenario_5_summary()

    print("\n" + "="*60)
    print("  ✅  All scenarios complete. Transcripts saved to test_transcripts/")
    print("="*60)
