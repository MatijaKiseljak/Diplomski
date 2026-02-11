from __future__ import annotations

from typing import Any, Dict, List, Union
import json

from django.conf import settings

from openai import OpenAI 


def _has_openai_key() -> bool:
    return bool(getattr(settings, "OPENAI_API_KEY", None) or (settings.__dict__.get("OPENAI_API_KEY")))


def _client() -> OpenAI:
    # SDK automatski čita OPENAI_API_KEY iz env-a ako je postavljen. :contentReference[oaicite:3]{index=3}
    # Ako želiš eksplicitno: OpenAI(api_key=settings.OPENAI_API_KEY)
    return OpenAI(api_key=getattr(settings, "OPENAI_API_KEY", None))


def _stub_generate(payload: Dict[str, Any]) -> Dict[str, Any]:
    content_type = payload.get("type")
    tone = payload.get("tone")
    title = (payload.get("title") or "").strip()
    language = payload.get("language") or "hr"
    length = payload.get("length")
    input_description = (payload.get("input_description") or "").strip()

    header = f"[{language}] {content_type} / {tone}"
    if title:
        header += f" — {title}"

    text = (
        f"{header}\n\n"
        f"Opis / input:\n{input_description}\n\n"
        "Generirani sadržaj (MVP):\n"
        "- Ključna poruka: ...\n"
        "- Prednosti: ...\n"
        "- CTA: ...\n"
    )

    meta = {
        "provider": "stub",
        "model": "stub-v1",
        "language": language,
        "requested_length": length,
    }

    return {"text": text, "meta": meta}


def _stub_suggest(signals: Dict[str, Any], payload: Dict[str, Any]) -> Dict[str, Any]:
    language = payload.get("language") or "hr"

    suggestions = [
        {
            "title": "Vikend akcija (prijedlog)",
            "reason": "Sezonski / vikend boost prodaje.",
            "offer": "10% popusta na odabrane artikle + besplatna dostava iznad 99€",
            "channels": ["newsletter", "social", "ads"],
            "copy_ideas": ["Kratka objava + CTA", "Newsletter s top 5 ponuda"],
        }
    ]

    meta = {
        "provider": "stub",
        "model": "stub-suggest-v1",
        "language": language,
        "signals_used": {k: (len(v) if isinstance(v, list) else 1) for k, v in (signals or {}).items()},
    }

    return {"suggestions": suggestions, "meta": meta}


def generate_marketing_content(payload: Dict[str, Any]) -> Dict[str, Any]:
    """
    Generiranje marketing teksta.
    Interface ostaje isti kao stub:
      -> {"text": "...", "meta": {...}}
    """
    engine = getattr(settings, "MARKETING_AI_ENGINE", "stub")
    if engine != "openai" or not _has_openai_key():
        return _stub_generate(payload)

    model = getattr(settings, "MARKETING_AI_MODEL", "gpt-4o-mini")

    content_type = payload.get("type")
    tone = payload.get("tone")
    title = (payload.get("title") or "").strip()
    language = payload.get("language") or "hr"
    length = payload.get("length")
    input_description = (payload.get("input_description") or "").strip()

     # --- Prompt rules (konzistentan output) ---
    wants_email = content_type in ("email", "newsletter")

    system = (
        "Ti si senior marketing copywriter za IT opremu.\n"
        "Pravila:\n"
        "- Ne izmišljaj popust/cijenu/specifikacije ako nisu eksplicitno u inputu.\n"
        "- Ako input ne sadrži postotak/iznos popusta, koristi općenite fraze tipa 'posebna ponuda'.\n"
        "- Ako input ne sadrži cijenu, nemoj navoditi cijene.\n"
        "- Piši jasno, uvjerljivo i konkretno.\n"
        "- Uključi CTA.\n"
        "- Ako je length zadan, ciljaj približno taj broj riječi (nije strogo).\n"
        "- Vrati isključivo gotov tekst, bez objašnjenja i bez dodatnih meta.\n"
    )

    if wants_email:
        output_format = (
            "FORMAT (obavezno):\n"
            "Subject: <kratak subject do 60 znakova>\n\n"
            "<tijelo emaila u 1-3 kratka odlomka>\n"
        )
    else:
        output_format = (
            "FORMAT:\n"
            "- Bez 'Subject:' linije.\n"
            "- Jedan gotov tekst spreman za objavu.\n"
        )

    user = (
        f"Jezik: {language}\n"
        f"Tip sadržaja: {content_type}\n"
        f"Ton: {tone}\n"
        f"Naslov (ako postoji): {title}\n"
        f"Ciljana duljina (riječi): {length}\n\n"
        f"Opis kampanje/proizvoda:\n{input_description}\n\n"
        f"{output_format}"
        "Napiši sada."
    )

    try:
        # Responses API preporučen za nove projekte. :contentReference[oaicite:4]{index=4}
        resp = _client().responses.create(
            model=model,
            input=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        )

        text = (resp.output_text or "").strip()

        meta = {
            "provider": "openai",
            "model": model,
            "language": language,
            "requested_length": length,
            "response_id": getattr(resp, "id", None),
        }

        return {"text": text, "meta": meta}

    except Exception as e:
        if getattr(settings, "MARKETING_AI_FALLBACK_TO_STUB", True):
            out = _stub_generate(payload)
            out["meta"]["fallback_reason"] = str(e)
            out["meta"]["provider"] = "stub_fallback"
            return out
        raise


from typing import Any, Dict, List, Union
import json


def suggest_marketing_actions(
    signals: Union[List[Dict[str, Any]], Dict[str, Any], None],
    payload: Dict[str, Any],
) -> Dict[str, Any]:
    """
    Predloži kampanje (ideje) na temelju signala.

    signals:
      - NOVO (preporučeno): List[{"type": str, "strength": float, "reason": str, ...}]
      - kompatibilno: Dict[str, Any] (legacy/mock)

    -> {"suggestions": [...], "meta": {...}}
    """
    engine = getattr(settings, "MARKETING_AI_ENGINE", "stub")
    if engine != "openai" or not _has_openai_key():
        return _stub_suggest(signals or [], payload)

    model = getattr(settings, "MARKETING_AI_MODEL", "gpt-4o-mini")
    language = (payload.get("language") or "hr").strip() or "hr"
    industry = (payload.get("industry") or "IT oprema").strip() or "IT oprema"

    # ---- normalize signals u listu (da ne pucamo na .items)
    normalized_signals: List[Dict[str, Any]] = []

    if isinstance(signals, list):
        normalized_signals = [s for s in signals if isinstance(s, dict)]
    elif isinstance(signals, dict):
        # legacy: pretvori dict u list (ključ -> type)
        for k, v in signals.items():
            normalized_signals.append(
                {
                    "type": str(k),
                    "strength": 0.5,
                    "reason": f"Legacy signal '{k}'",
                    "value": v,
                }
            )
    else:
        normalized_signals = []

    # Za prompt: AI bolje radi kad ima i JSON i “human readable” sažetak
    signals_json = json.dumps(normalized_signals, ensure_ascii=False)

    signal_lines = []
    for s in normalized_signals:
        signal_lines.append(
            f"- {s.get('type')} | snaga: {s.get('strength')} | razlog: {s.get('reason')}"
        )
    signals_text = "\n".join(signal_lines) if signal_lines else "- (nema signala)"

    system = (
        f"Ti si marketing strateg za {industry}. "
        "Predloži 3 kampanje koje su izvedive i konkretne. "
        "Ne budi općenit. "
        "Vrati striktno JSON u dogovorenom formatu (bez dodatnog teksta)."
    )

    user = (
        f"Jezik: {language}\n"
        f"Signali (sažetak):\n{signals_text}\n\n"
        f"Signali (JSON): {signals_json}\n\n"
        "Vrati JSON točno u ovom formatu:\n"
        "{\n"
        '  "suggestions": [\n'
        "    {\n"
        '      "title": "...",\n'
        '      "reason": "...",\n'
        '      "offer": "...",\n'
        '      "channels": ["newsletter","social","ads"],\n'
        '      "copy_ideas": ["...","..."]\n'
        "    }\n"
        "  ]\n"
        "}\n"
    )

    try:
        resp = _client().responses.create(
            model=model,
            input=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        )

        raw = (resp.output_text or "").strip()

        # očekujemo JSON — ali da budemo robustni:
        # 1) prvo pokušaj direktno json.loads
        # 2) ako fail, pokušaj izvući prvi {...} blok (rudimentarno)
        try:
            data = json.loads(raw)
        except Exception:
            start = raw.find("{")
            end = raw.rfind("}")
            if start != -1 and end != -1 and end > start:
                data = json.loads(raw[start : end + 1])
            else:
                raise

        suggestions: List[Dict[str, Any]] = data.get("suggestions") or []

        meta = {
            "provider": "openai",
            "model": model,
            "language": language,
            "response_id": getattr(resp, "id", None),
            # audit-friendly: spremi sažete signale + count
            "signals_used_count": len(normalized_signals),
            "signals_used": normalized_signals,
        }

        return {"suggestions": suggestions, "meta": meta}

    except Exception as e:
        if getattr(settings, "MARKETING_AI_FALLBACK_TO_STUB", True):
            out = _stub_suggest(normalized_signals, payload)
            out_meta = out.get("meta") or {}
            out_meta["fallback_reason"] = str(e)
            out_meta["provider"] = "stub_fallback"
            out["meta"] = out_meta
            return out
        raise
