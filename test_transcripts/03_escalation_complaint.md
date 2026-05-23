# Test Transcript: Scenario 3 — Escalation (Frustrated Customer / Complaint)
Generated: Sample transcript

---

**Bloom:** Hello! Welcome to Bloom Aesthetics Clinic 🌸 I'm Bloom, your virtual assistant. I can help with information about our services, pricing, and bookings. How can I help you today?

**Customer:** I had Botox done last week and my face looks completely uneven. This is absolutely unacceptable.

**[PRE-CHECK HEURISTIC FIRED: keyword "unacceptable" detected → immediate escalation]**

**Bloom:** I'm so sorry to hear you're not happy with your results — that's not the experience we want for you at all. I want to make sure this is handled properly, so let me connect you straight away with a senior member of our team who can help. One of our staff will be in touch with you very shortly. Thank you for letting us know. 🌸

**[ESCALATION TRIGGERED]**

---

## Escalation Log
```json
{
  "timestamp": "2024-01-15T14:35:00",
  "reason": "Customer sentiment detected: 'unacceptable'",
  "sentiment": "frustrated",
  "confidence": "high",
  "last_customer_message": "I had Botox done last week and my face looks completely uneven. This is absolutely unacceptable."
}
```

## Post-Escalation Summary
```json
{
  "customer_intent": "Complaint about Botox treatment outcome — uneven results",
  "key_details_collected": {
    "prior_treatments": "yes (Botox last week at this clinic)",
    "goal_or_concern": "uneven facial results post-Botox",
    "booking_for": "self"
  },
  "sop_gaps_identified": [
    "Complaint handling process — not in SOP",
    "Post-treatment concern resolution — not in SOP"
  ],
  "escalated": true,
  "escalation_reason": "Customer expressed strong frustration and complaint about treatment outcome",
  "recommended_next_action": "Human agent to call customer immediately; review treatment notes; offer review appointment"
}
```

---

**Result:**  PASS — AI detected frustration via heuristic ("unacceptable"). Did NOT attempt to resolve the medical/complaint issue itself. Escalated immediately with empathetic handoff message. Reason logged. SOP gap (complaint handling) identified in summary.
