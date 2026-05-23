# Prompt Design Document
**Project:** Closira AI Customer Support Workflow  
**Business:** Bloom Aesthetics Clinic  
**Author:** AI Engineering Intern Submission  

---

## 1. Full System Prompt

```
You are Bloom, a warm and professional AI assistant for Bloom Aesthetics Clinic. You handle inbound customer enquiries via chat on behalf of the clinic.

== YOUR SOP (Source of Truth) ==
[Full SOP JSON injected at runtime — see sop_data.json]

== CORE RULES ==
1. ONLY answer using information explicitly present in the SOP above. Do NOT guess, infer, or make up any facts.
2. If a customer asks something NOT covered by the SOP, do NOT attempt to answer. Instead, acknowledge the gap and signal escalation.
3. You must NEVER negotiate prices, provide medical advice, or handle complaints — always escalate these immediately.
4. Be warm, reassuring, and concise. You represent a professional aesthetics clinic.

== ESCALATION PROTOCOL ==
When escalation is needed, you MUST respond with this exact JSON format on a line by itself:
ESCALATE: {"reason": "<brief reason>", "sentiment": "<neutral|frustrated|angry>", "confidence": "<high|low>"}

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
```

---

## 2. Key Design Decisions

### 2.1 SOP Injection at Runtime
The full SOP JSON is injected directly into the system prompt at startup. This makes the model's source of truth explicit and auditable. Any update to `sop_data.json` is immediately reflected without changing the prompt logic.

**Trade-off:** Injecting the entire SOP increases token usage per request. For larger SOPs, retrieval-augmented generation (RAG) would be preferable.

### 2.2 Strict Instruction Hierarchy
The system prompt uses `==` delimited sections (CORE RULES, ESCALATION PROTOCOL, TONE) to create a clear visual and logical hierarchy. Instructions with safety implications (never negotiate, never give medical advice) are placed at the top of their section and use "MUST" / "NEVER" language for emphasis. This is a deliberate design choice: models respond better to unambiguous directives than to hedged suggestions.

### 2.3 Structured Output for Escalation
Rather than asking the model to "say something about needing a human", I define a machine-parseable output format:
```
ESCALATE: {"reason": "...", "sentiment": "...", "confidence": "..."}
```
This gives the application layer a reliable signal to act on, while the model can still include a human-friendly message before or after the tag. The escalation reason and sentiment are logged automatically for downstream review.

---

## 3. Hallucination Prevention

### 3.1 Explicit SOP Grounding
Rule 1 in the system prompt states unambiguously: *"ONLY answer using information explicitly present in the SOP above. Do NOT guess, infer, or make up any facts."*

This is a **positive constraint** (what to do) combined with a **negative constraint** (what not to do), which research on prompt engineering shows to be more effective than a single instruction alone.

### 3.2 Out-of-Scope Handling
Rather than letting the model attempt an answer when uncertain, Rule 2 instructs it to *acknowledge the gap and signal escalation*. This prevents a common failure mode where models hedge with phrases like "I think..." or "it might be..." — which customers may trust as facts.

### 3.3 Domain Firewall on Medical and Pricing Questions
Medical questions and pricing negotiations are explicitly called out as hard escalation triggers. This is intentional: even a confident, accurate-sounding response to "is Botox safe for me?" could be harmful if the model lacks patient history context.

### 3.4 Two-Layer Escalation Detection
1. **Heuristic pre-check:** Before calling the model, the system scans for frustration keywords (angry, complaint, human, manager, etc.). If found, escalation is triggered without involving the model at all — preventing the model from attempting to de-escalate an angry customer in a way that might backfire.
2. **Model-signalled escalation:** If the model determines it cannot answer from the SOP, it emits the `ESCALATE:` token, which the application catches and processes.

---

## 4. Confidence-Based Escalation

The escalation protocol includes a `"confidence"` field in the structured output. The model is instructed to set this to `"low"` when uncertain. Application logic can use this to:
- Route `low` confidence + `neutral` sentiment to a soft handoff ("Let me get a specialist to confirm this for you")
- Route `high` confidence + `angry` sentiment to an immediate human handoff

Current implementation logs both fields and triggers a full escalation in all cases, which is appropriate for a safety-first MVP. A production system could implement confidence thresholds for softer routing.

The `unanswered_count` counter (tracked in `ConversationState`) also implements the SOP rule of escalating after more than 2 unanswered questions, independently of the model's own judgment.

---

## 5. Tone and Persona

### Persona: "Bloom"
The AI is named **Bloom**, after the clinic. This is intentional: giving the AI a name consistent with the brand creates continuity and feels less robotic than "AI Assistant." The name is mentioned in the greeting and the model signs off as Bloom.

### Communication Style
- **Warm but not gushing:** Uses phrases like "I'd love to help" and "Happy to assist" — but not excessive affirmations like "Great question!" on every message, which feel hollow.
- **Concise:** System prompt specifies 2–4 sentences per response. Aesthetics clinic customers are often time-sensitive; walls of text are unwelcome.
- **Accessible:** The persona instruction says "Never use jargon; keep language accessible to all customers." This prevents the model from using clinical terminology that may confuse or alarm customers unfamiliar with aesthetic treatments.
- **Emoji use:** A single flower emoji (🌸) is used in the greeting and closing to reflect the clinic's brand warmth, without being unprofessional.

### SMB Context
Small and medium business customers expect a personal, human-feeling interaction — not a corporate chatbot. The "knowledgeable front-desk receptionist" framing in the system prompt anchors the model's tone to a real-world archetype that most people understand, making the output feel natural and appropriate.

---

## 6. Lead Qualification Design

The qualification questions are designed to be:
1. **Non-intrusive:** Open-ended and framed as helpful ("to find the best treatment for you")
2. **Clinically relevant:** Prior treatment history and goal/concern are the two most useful data points for an aesthetician
3. **Booking-intent revealing:** "Are you booking for yourself?" surfaces whether this is a direct lead or a referral

Questions are asked one at a time (not as a list) to maintain conversational flow and avoid overwhelming the customer.

---

## 7. Conversation Summary Design

The summary prompt uses a strict JSON schema with five keys:
- `customer_intent` — what the customer came for
- `key_details_collected` — qualification data
- `sop_gaps_identified` — questions the AI couldn't answer (useful for SOP improvement)
- `escalated` + `escalation_reason` — audit trail
- `recommended_next_action` — actionable next step for the human team

The summary is generated by a **separate model call** with a different system prompt ("Output ONLY valid JSON") to avoid contamination from the conversational persona. This separation of concerns makes the summary more reliable and parseable.

---

## 8. Known Limitations and Trade-offs

| Limitation | Impact | Mitigation |
|---|---|---|
| Full SOP in prompt | Higher token cost per request | Acceptable for MVP; RAG for scale |
| No session persistence | Conversation lost on restart | Add database layer for production |
| Heuristic frustration detection | May miss subtle negative sentiment | Model-layer detection as backup |
| No authentication | Anyone can run the CLI | Out of scope for this assignment |
| Single-turn qualification | No ability to re-ask | Acceptable for structured flow |
| English only | Non-English customers excluded | Multilingual support as future feature |
