import re
from dataclasses import dataclass

from ..models import EmailAICategory, EmailAIRisk, EmailAIAllowedResponse


@dataclass
class AIResult:
    category: str
    confidence: float
    summary: str
    risk: str
    allowed_response: str


def _normalize(text: str) -> str:
    return (text or "").strip().lower()


def classify_email_rules(subject: str, body: str) -> AIResult:
    s = _normalize(subject)
    b = _normalize(body)
    text = f"{s}\n{b}"

    # 1) Legal / GDPR / prijetnje (vrlo visok rizik, nema odgovora)
    if re.search(r"\bgdpr\b|\bbrisanje\b|\bodvjetnik\b|\btužb|\bprijetn", text):
        return AIResult(
            category=EmailAICategory.LEGAL_SENSITIVE,
            confidence=0.85,
            summary="Osjetljiv/pravni upit (GDPR/prijetnja/odvjetnik).",
            risk=EmailAIRisk.VERY_HIGH,
            allowed_response=EmailAIAllowedResponse.NONE,
        )

    # 2) Spam / phishing
    if re.search(r"\bbitcoin\b|\bcrypto\b|\binvest\b|\baffiliate\b|\bviagra\b|\bphishing\b", text):
        return AIResult(
            category=EmailAICategory.SPAM,
            confidence=0.90,
            summary="Vjerojatno spam/marketinški ili phishing sadržaj.",
            risk=EmailAIRisk.LOW,
            allowed_response=EmailAIAllowedResponse.NONE,
        )

    # 3) Račun / dokumentacija
    if re.search(r"\bračun\b|\binvoice\b|\br1\b|\bfaktura\b|\bponud", text) and re.search(r"\bračun\b|\bfaktura\b|\binvoice\b", text):
        return AIResult(
            category=EmailAICategory.INVOICE_DOCUMENTATION,
            confidence=0.75,
            summary="Upit vezan uz račun/fakturu/dokumentaciju.",
            risk=EmailAIRisk.LOW,
            allowed_response=EmailAIAllowedResponse.FULL,
        )

    # 4) Povrat / odustanak
    if re.search(r"\bpovrat\b|\bodustaj\b|\brefund\b|\bzamjen", text):
        return AIResult(
            category=EmailAICategory.RETURN_REQUEST,
            confidence=0.78,
            summary="Kupac traži povrat/odustanak ili zamjenu.",
            risk=EmailAIRisk.MEDIUM,
            allowed_response=EmailAIAllowedResponse.FULL,
        )

    # 5) Reklamacija / neispravan proizvod (visok rizik, samo draft)
    if re.search(r"\bne radi\b|\bkvar\b|\bneisprav\b|\breklamac", text):
        return AIResult(
            category=EmailAICategory.COMPLAINT,
            confidence=0.80,
            summary="Reklamacija ili prijava neispravnog proizvoda.",
            risk=EmailAIRisk.HIGH,
            allowed_response=EmailAIAllowedResponse.DRAFT,
        )

    # 6) Status narudžbe / dostava
    if re.search(r"\bgdje je\b|\bstatus\b|\btracking\b|\bpaket\b|\bdostav", text):
        return AIResult(
            category=EmailAICategory.ORDER_STATUS,
            confidence=0.75,
            summary="Upit o statusu narudžbe/dostave.",
            risk=EmailAIRisk.MEDIUM,
            allowed_response=EmailAIAllowedResponse.FULL,
        )

    # 7) Problem s narudžbom / webshopom
    if re.search(r"\bne mogu\b|\bcheckout\b|\bkošaric|\bplaćan|\berror\b", text):
        return AIResult(
            category=EmailAICategory.ORDER_PROBLEM,
            confidence=0.72,
            summary="Problem pri naručivanju ili u webshop procesu.",
            risk=EmailAIRisk.MEDIUM,
            allowed_response=EmailAIAllowedResponse.FULL,
        )

    # 8) Količinski popust (visok rizik, samo draft)
    if re.search(r"\bkoličin\b|\bpopust\b|\b10 kom\b|\b20 kom\b|\bquantity\b", text):
        return AIResult(
            category=EmailAICategory.BULK_DISCOUNT,
            confidence=0.70,
            summary="Upit o količinskom popustu.",
            risk=EmailAIRisk.HIGH,
            allowed_response=EmailAIAllowedResponse.DRAFT,
        )

    # 9) Dostupnost artikla
    if re.search(r"\bna stanju\b|\bdostupn\b|\bkad stiž", text):
        return AIResult(
            category=EmailAICategory.PRODUCT_AVAILABILITY,
            confidence=0.70,
            summary="Upit o dostupnosti ili terminu dolaska artikla.",
            risk=EmailAIRisk.MEDIUM,
            allowed_response=EmailAIAllowedResponse.DRAFT,
        )

    # 10) Tehničko pitanje
    if re.search(r"\bkompatibil\b|\bpodržav\b|\bspec\b|\bdriver\b|\bport\b|\bhdmi\b|\busb\b", text):
        return AIResult(
            category=EmailAICategory.TECHNICAL_PRODUCT_QUESTION,
            confidence=0.68,
            summary="Tehničko pitanje o kompatibilnosti/specifikacijama.",
            risk=EmailAIRisk.MEDIUM,
            allowed_response=EmailAIAllowedResponse.FULL,
        )

    # 11) Savjet / preporuka proizvoda
    if re.search(r"\bpreporu\b|\bkoji\b.*\blaptop\b|\bza programir", text):
        return AIResult(
            category=EmailAICategory.PRODUCT_RECOMMENDATION,
            confidence=0.65,
            summary="Kupac traži preporuku proizvoda.",
            risk=EmailAIRisk.LOW,
            allowed_response=EmailAIAllowedResponse.FULL,
        )

    # 12) Upit za ponudu / R1
    if re.search(r"\bponud\b|\br1\b|\bza firmu\b|\bponuda\b", text):
        return AIResult(
            category=EmailAICategory.QUOTE_REQUEST,
            confidence=0.65,
            summary="Upit za ponudu (B2B/R1).",
            risk=EmailAIRisk.MEDIUM,
            allowed_response=EmailAIAllowedResponse.DRAFT,
        )

    # Fallback: nekategorizirano
    return AIResult(
        category=EmailAICategory.UNCATEGORIZED,
        confidence=0.40,
        summary="Nije jasno u koju kategoriju spada – potrebno ručno označavanje.",
        risk=EmailAIRisk.LOW,
        allowed_response=EmailAIAllowedResponse.DRAFT,
    )
