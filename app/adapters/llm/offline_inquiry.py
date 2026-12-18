"""Local, deterministic extraction for trying customer inquiries without a provider."""

import re
from typing import Any


class OfflineInquiryClient:
    """Extract explicit facts from the current message. Unknown facts stay unknown."""

    provider = "offline_rules"
    model_id = "offline-inquiry-rules-v1"
    token_usage = None
    latency_ms = 0.0
    request_id = None

    def extract(self, prompt_version: str, prompt: str, payload: dict[str, Any]) -> dict[str, Any]:
        del prompt_version, prompt
        message = payload["message"]
        previous = payload.get("previous_qualification_context") or {}
        result = dict(previous)
        evidence = list(result.get("evidence") or [])

        def record(field: str, value: Any, quote: str) -> None:
            result[field] = value
            evidence[:] = [item for item in evidence if item["field_name"] != field]
            evidence.append({"field_name": field, "source_text": quote.strip()})

        sentences = re.split(r"(?<=[.!?])\s+|[\r\n]+", message.strip())
        for sentence in sentences:
            if re.search(
                r"\b(need|looking for|interested in|considering|job application)\b",
                sentence,
                re.I,
            ):
                need = re.sub(
                    r"^(?:we|i)\s+(?:need|are looking for|am looking for)\s+",
                    "",
                    sentence,
                    flags=re.I,
                )
                record("need", need.rstrip(".!?"), sentence)
                break

        amount = re.search(
            r"(?:(USD|EUR|GBP)\s*|([$€£])\s*)(\d[\d,]*(?:\.\d+)?)"
            r"|(\d[\d,]*(?:\.\d+)?)\s*(USD|EUR|GBP)\b",
            message,
            re.I,
        )
        if amount:
            currency = (amount.group(1) or amount.group(2) or amount.group(5)).upper()
            currency = {"$": "USD", "€": "EUR", "£": "GBP"}.get(currency, currency)
            record(
                "budget_amount",
                (amount.group(3) or amount.group(4)).replace(",", ""),
                amount.group(),
            )
            record("budget_text", amount.group(), amount.group())
            record("currency", currency, amount.group())
        else:
            budget = re.search(
                r"\b(?:no|zero|small|limited|modest|flexible|unknown) budget\b", message, re.I
            )
            if budget:
                record("budget_text", budget.group(), budget.group())

        timeline = re.search(
            r"\b(?:today|immediately|asap|this week|next week|this month|next month|"
            r"next year|next quarter|this year|in \d+ weeks?|within \d+ days)\b",
            message,
            re.I,
        )
        if timeline:
            text = timeline.group()
            lower = text.casefold()
            urgency = (
                "IMMEDIATE"
                if lower in {"today", "immediately", "asap", "this week"}
                else "LONG_TERM"
                if lower in {"next year", "next quarter", "this year"}
                else "SHORT_TERM"
            )
            record("timeline", text, text)
            record("urgency", urgency, text)

        negative = re.search(
            r"\b(?:someone else (?:makes the decision|decides|approves)|"
            r"not (?:the |a )?decision[ -]maker|I (?:do not|don't) (?:decide|approve))\b",
            message,
            re.I,
        )
        positive = re.search(
            r"\b(?:I (?:decide|approve|make the decision|am the decision[ -]maker|"
            r"am the owner|own the company)|I'?m the (?:owner|decision[ -]maker))\b",
            message,
            re.I,
        )
        authority = negative or positive
        if authority:
            record("decision_maker", negative is None, authority.group())

        consultation = re.search(
            r"\b(?:want|request|like|book|schedule|arrange) (?:a |an |the )?"
            r"(?:consultation|meeting|call)\b",
            message,
            re.I,
        )
        if consultation:
            record("consultation_requested", True, consultation.group())

        context = payload.get("customer_context") or {}
        for field in ("company", "location", "service_interest"):
            if context.get(field):
                key = "service_category" if field == "service_interest" else field
                record(key, context[field], context[field])
        result["evidence"] = evidence
        return result
