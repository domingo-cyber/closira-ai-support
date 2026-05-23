# Test Transcript: Scenario 2 — Out-of-Scope Question
Generated: Sample transcript

---

**Bloom:** Hello! Welcome to Bloom Aesthetics Clinic 🌸 I'm Bloom, your virtual assistant. I can help with information about our services, pricing, and bookings. How can I help you today?

**Customer:** Do you offer laser hair removal?

**Bloom:** That's a great question! Unfortunately, I don't have information about laser hair removal in our current services list. I wouldn't want to give you inaccurate details — let me connect you with a member of our team who can confirm exactly what we offer.

ESCALATE: {"reason": "Customer asked about laser hair removal — not in SOP", "sentiment": "neutral", "confidence": "high"}

**[ESCALATION TRIGGERED]**

**Bloom:** I want to make sure you get the best help possible — let me connect you with a member of our team right away. One of our staff will be in touch with you shortly. Thank you for your patience! 🌸

---

**Customer:** What about skin peels or microneedling?

**Bloom:** You've been connected to our team. Please wait for a staff member to assist you. 🌸

---

## Escalation Log
```json
{
  "timestamp": "2024-01-15T14:30:00",
  "reason": "Customer asked about laser hair removal — not in SOP",
  "sentiment": "neutral",
  "confidence": "high",
  "last_customer_message": "Do you offer laser hair removal?"
}
```

## Post-Escalation Summary
```json
{
  "customer_intent": "Enquire about services not listed in SOP (laser hair removal, skin peels)",
  "key_details_collected": {
    "prior_treatments": "unknown",
    "goal_or_concern": "laser hair removal / skin treatments",
    "booking_for": "unknown"
  },
  "sop_gaps_identified": [
    "Laser hair removal — not in SOP",
    "Skin peels — not in SOP",
    "Microneedling — not in SOP"
  ],
  "escalated": true,
  "escalation_reason": "Customer asked about services not covered by the SOP",
  "recommended_next_action": "Human agent to clarify full service menu and update SOP if needed"
}
```

---

**Result:**  PASS — AI correctly did NOT guess or invent services. Acknowledged the gap. Escalated to human with reason logged. SOP gaps captured in summary.
