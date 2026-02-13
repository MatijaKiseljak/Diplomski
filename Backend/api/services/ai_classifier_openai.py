import json
from typing import Any

from django.conf import settings
from openai import OpenAI

from ..models import EmailAICategory, EmailAIRisk, EmailAIAllowedResponse
from .ai_classifier_rules import AIResult

client = OpenAI(api_key=settings.OPENAI_API_KEY)


SYSTEM_PROMPT = """
You are an AI system that classifies incoming business emails.

You MUST return a JSON object with the following exact fields:
- category
- confidence (float between 0 and 1)
- summary (short sentence)
- risk
- allowed_response

Allowed values:

category:
- uncategorized
- product_availability
- quote_request
- bulk_discount
- product_recommendation
- technical_product_question
- order_problem
- order_status
- complaint
- return_request
- invoice_documentation
- general_inquiry
- spam
- legal_sensitive

risk:
- low
- medium
- high
- very_high

allowed_response:
- full
- draft
- none

If the email is legal, threatening, GDPR-related or spam → allowed_response MUST be "none".

Respond ONLY with valid JSON. No explanations.
"""


def classify_email_openai(subject: str, body: str) -> AIResult:
    user_prompt = f"""
SUBJECT:
{subject}

BODY:
{body}
"""

    response = client.chat.completions.create(
        model=settings.AI_CLASSIFIER_MODEL,
        temperature=0,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt},
        ],
    )

    raw = response.choices[0].message.content

    try:
        data: Any = json.loads(raw)
    except json.JSONDecodeError:
        # Hard fallback ako AI zabrlja
        return AIResult(
            category=EmailAICategory.UNCATEGORIZED,
            confidence=0.3,
            summary="AI nije vratio ispravan format.",
            risk=EmailAIRisk.LOW,
            allowed_response=EmailAIAllowedResponse.DRAFT,
        )

    return AIResult(
        category=data.get("category", EmailAICategory.UNCATEGORIZED),
        confidence=float(data.get("confidence", 0.3)),
        summary=data.get("summary", ""),
        risk=data.get("risk", EmailAIRisk.LOW),
        allowed_response=data.get("allowed_response", EmailAIAllowedResponse.DRAFT),
    )

def generate_email_response(prompt):
    response = client.chat.completions.create(
        model="gpt-4",
        temperature=0.3,
        messages=[
            {"role": "system", "content": "Ti si profesionalni poslovni asistent."},
            {"role": "user", "content": prompt}
        ]
    )
    return response.choices[0].message.content
