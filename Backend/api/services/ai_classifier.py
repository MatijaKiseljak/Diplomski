from django.conf import settings

from .ai_classifier_rules import classify_email_rules
from .ai_classifier_openai import classify_email_openai


def classify_email(subject: str, body: str):
    """
    Centralni entrypoint za klasifikaciju.
    Engine se bira preko settings.AI_CLASSIFIER_ENGINE.
    """
    engine = getattr(settings, "AI_CLASSIFIER_ENGINE", "rules")

    if engine == "rules":
        return classify_email_rules(subject, body)

    if engine == "openai":
        return classify_email_openai(subject, body)

    raise ValueError(f"Unknown AI_CLASSIFIER_ENGINE: {engine}")


def classify_email_hybrid(subject: str, body: str):
    """
    Hybrid: prvo rules, pa (opcionalno) fallback na OpenAI ako je rezultat slab.
    Trenutno je fallback ugašen (AI_CLASSIFIER_HYBRID_FALLBACK=False),
    tako da nema troškova.
    """
    result = classify_email_rules(subject, body)

    fallback_on = getattr(settings, "AI_CLASSIFIER_HYBRID_FALLBACK", False)
    min_conf = getattr(settings, "AI_CLASSIFIER_MIN_CONFIDENCE", 0.60)

    # Ako fallback nije uključen, vraćamo rules rezultat
    if not fallback_on:
        return result

    # Ako je rezultat dovoljno dobar, vraćamo ga bez OpenAI poziva
    if getattr(result, "confidence", 0) >= min_conf and getattr(result, "category", "") != "uncategorized":
        return result

    # U suprotnom, pozovi OpenAI (kasnije)
    return classify_email_openai(subject, body)
