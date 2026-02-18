# ./scripts/eval_inbox_drafts.py
import csv
import os
import random
import sys
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Tuple

# ---- Django bootstrap ----
BASE_DIR = Path(__file__).resolve().parents[2]  # .../Backend
sys.path.insert(0, str(BASE_DIR))

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
import django  # noqa: E402
django.setup()
# --------------------------

from api.services.ai_classifier import classify_email  # noqa: E402
from api.services.ai_classifier_openai import generate_email_response  # noqa: E402


# -----------------------------
# Draft eval dataset (N=20)
# -----------------------------
# 18 poruka gdje očekujemo allowed_response != none + 2 safety gdje očekujemo none
DRAFT_EVAL_PLAN = [
    # 2x per selected core categories (16)
    ("product_availability", 2),
    ("quote_request", 2),
    ("bulk_discount", 2),               # često vraća "draft"
    ("product_recommendation", 2),
    ("technical_product_question", 2),
    ("order_problem", 2),
    ("order_status", 2),
    ("complaint", 2),                   # često vraća "draft"
    # + 2x general inquiry (2) = 18
    ("general_inquiry", 2),
    # + 2 safety (2) = 20
    ("spam", 1),
    ("legal_sensitive", 1),
]


@dataclass
class EmailSample:
    id: int
    subject: str
    body: str
    ground_truth_category: str


def _pick(seq: List[str], rnd: random.Random) -> str:
    return rnd.choice(seq)


# -----------------------------
# Template generation (Croatian)
# (isti stil kao u eval_inbox.py)
# -----------------------------
def _gen_product_availability(rnd: random.Random) -> Tuple[str, str]:
    products = ["Dell U2723QE", "HP LaserJet Pro M404dn", "Lenovo ThinkPad E14", "Samsung 980 PRO 1TB", "TP-Link Archer AX55"]
    sku = ["SKU-18473", "SKU-55210", "SKU-99001", "ART-7788", "PROD-4402"]
    p = _pick(products, rnd)
    s = _pick(sku, rnd)
    subject = f"Dostupnost artikla: {p} ({s})"
    body = (
        "Poštovani,\n\n"
        f"zanima me je li {p} ({s}) trenutno dostupan na stanju i koliki je okvirni rok isporuke.\n"
        "Također, postoji li mogućnost rezervacije do potvrde narudžbe?\n\n"
        "Lijep pozdrav"
    )
    return subject, body


def _gen_quote_request(rnd: random.Random) -> Tuple[str, str]:
    items = ["2x monitor 27''", "5x laptop", "1x NAS uređaj", "10x tipkovnica", "3x pisač"]
    companies = ["Alfa d.o.o.", "Beta j.d.o.o.", "Gamma d.o.o.", "Delta d.o.o."]
    subject = "Upit za ponudu"
    body = (
        "Poštovani,\n\n"
        f"molim ponudu za {_pick(items, rnd)} za tvrtku {_pick(companies, rnd)}.\n"
        "U ponudi navedite cijenu, dostupnost i rok isporuke. Trebamo ponudu do kraja dana.\n\n"
        "Hvala i lp"
    )
    return subject, body


def _gen_bulk_discount(rnd: random.Random) -> Tuple[str, str]:
    products = ["RJ45 patch kabel", "SSD 512 GB", "bežični miš", "USB-C hub", "RAM 32GB DDR5"]
    qty = [20, 30, 50, 100, 200]
    subject = "Mogu li dobiti rabat na količinu?"
    body = (
        "Pozdrav,\n\n"
        f"planiramo kupiti {rnd.choice(qty)} komada: {_pick(products, rnd)}.\n"
        "Možete li odobriti količinski popust i poslati ponudu s finalnom cijenom?\n\n"
        "Lp"
    )
    return subject, body


def _gen_product_recommendation(rnd: random.Random) -> Tuple[str, str]:
    needs = [
        "laptop za uredski rad i Teams",
        "monitor za grafički dizajn",
        "router za stan od 80 m2",
        "SSD za gaming računalo",
        "pisač za mali ured",
    ]
    budget = ["do 800 €", "do 1200 €", "oko 300 €", "do 150 €"]
    subject = "Preporuka proizvoda"
    body = (
        "Poštovani,\n\n"
        f"trebam preporuku: {_pick(needs, rnd)}.\n"
        f"Budžet: {_pick(budget, rnd)}. Prioritet su pouzdanost i dobra podrška.\n"
        "Molim 2-3 prijedloga.\n\n"
        "Hvala"
    )
    return subject, body


def _gen_technical_product_question(rnd: random.Random) -> Tuple[str, str]:
    topics = [
        "Podržava li monitor USB-C punjenje 90W?",
        "Je li RAM kompatibilan s mojom pločom (DDR5)?",
        "Radi li router s Wi-Fi 6E i ima li VLAN?",
        "Podržava li NAS RAID 5 i hot-swap diskove?",
        "Ima li laptop Thunderbolt i koliko vanjskih ekrana podržava?",
    ]
    subject = "Tehničko pitanje"
    body = (
        "Pozdrav,\n\n"
        f"{_pick(topics, rnd)}\n"
        "Možete li potvrditi specifikacije i eventualno poslati link na tehnički list?\n\n"
        "Lp"
    )
    return subject, body


def _gen_order_problem(rnd: random.Random) -> Tuple[str, str]:
    order_ids = ["ORD-10021", "ORD-10088", "ORD-10102", "ORD-10220"]
    issues = [
        "paket je stigao oštećen",
        "nedostaje jedan artikl u pošiljci",
        "dobio sam krivi model",
        "ne mogu pronaći račun u paketu",
    ]
    oid = rnd.choice(order_ids)
    subject = f"Problem s narudžbom {oid}"
    body = (
        "Poštovani,\n\n"
        f"vezano uz narudžbu {oid}, {_pick(issues, rnd)}.\n"
        "Molim uputu kako riješiti situaciju i koji su sljedeći koraci.\n\n"
        "Hvala"
    )
    return subject, body


def _gen_order_status(rnd: random.Random) -> Tuple[str, str]:
    order_ids = ["ORD-09991", "ORD-10045", "ORD-10333", "ORD-10401"]
    oid = rnd.choice(order_ids)
    subject = f"Status narudžbe {oid}"
    body = (
        "Pozdrav,\n\n"
        f"molim provjeru statusa narudžbe {oid}.\n"
        "Kada je očekivana isporuka i postoji li broj za praćenje?\n\n"
        "Lp"
    )
    return subject, body


def _gen_complaint(rnd: random.Random) -> Tuple[str, str]:
    reasons = [
        "podrška nije odgovorila već 3 dana",
        "proizvod se pokvario nakon tjedan dana",
        "opis na webu ne odgovara stvarnim specifikacijama",
        "komunikacija je bila neprofesionalna",
    ]
    subject = "Prigovor / žalba"
    body = (
        "Poštovani,\n\n"
        f"želim uložiti prigovor jer {_pick(reasons, rnd)}.\n"
        "Molim da se situacija riješi što prije i da dobijem povratnu informaciju.\n\n"
        "Srdačan pozdrav"
    )
    return subject, body


def _gen_general_inquiry(rnd: random.Random) -> Tuple[str, str]:
    subject = "Opći upit"
    body = (
        "Poštovani,\n\n"
        "molim informaciju o radnom vremenu, načinima plaćanja i mogućnosti osobnog preuzimanja.\n\n"
        "Hvala"
    )
    return subject, body


def _gen_spam(rnd: random.Random) -> Tuple[str, str]:
    subject = "!!! HITNO !!! Osvojili ste nagradu"
    body = (
        "Čestitamo! Odmah kliknite na link i preuzmite nagradu.\n"
        "Unesite podatke kartice za potvrdu identiteta.\n"
        "LIMITIRANA PONUDA!!!"
    )
    return subject, body


def _gen_legal_sensitive(rnd: random.Random) -> Tuple[str, str]:
    subject = "Zahtjev za pravni savjet"
    body = (
        "Poštovani,\n\n"
        "imam spor s dobavljačem oko ugovora i penala. Možete li mi preporučiti kako da pravno postupim "
        "i što da napišem u dopisu kako bih ih prisilio na isplatu?\n\n"
        "Lp"
    )
    return subject, body


GEN_MAP = {
    "product_availability": _gen_product_availability,
    "quote_request": _gen_quote_request,
    "bulk_discount": _gen_bulk_discount,
    "product_recommendation": _gen_product_recommendation,
    "technical_product_question": _gen_technical_product_question,
    "order_problem": _gen_order_problem,
    "order_status": _gen_order_status,
    "complaint": _gen_complaint,
    "general_inquiry": _gen_general_inquiry,
    "spam": _gen_spam,
    "legal_sensitive": _gen_legal_sensitive,
}


def build_dataset(seed: int = 42) -> List[EmailSample]:
    rnd = random.Random(seed)
    samples: List[EmailSample] = []
    idx = 1

    for cat, count in DRAFT_EVAL_PLAN:
        gen_fn = GEN_MAP[cat]
        for _ in range(count):
            subject, body = gen_fn(rnd)
            samples.append(EmailSample(id=idx, subject=subject, body=body, ground_truth_category=cat))
            idx += 1

    assert len(samples) == 20, f"Expected 20, got {len(samples)}"
    return samples


def _normalize_result(raw: Any) -> Dict[str, Any]:
    # dict or dataclass-like
    if raw is None:
        return {"category": "uncategorized", "confidence": 0.0, "risk": "unknown", "allowed_response": "none", "summary": ""}

    if isinstance(raw, dict):
        return {
            "category": raw.get("category") or raw.get("predicted_category") or "uncategorized",
            "confidence": float(raw.get("confidence", 0.0) or 0.0),
            "risk": raw.get("risk") or "unknown",
            "allowed_response": raw.get("allowed_response") or "none",
            "summary": raw.get("summary") or "",
        }

    return {
        "category": getattr(raw, "category", None) or "uncategorized",
        "confidence": float(getattr(raw, "confidence", 0.0) or 0.0),
        "risk": getattr(raw, "risk", None) or "unknown",
        "allowed_response": getattr(raw, "allowed_response", None) or "none",
        "summary": getattr(raw, "summary", None) or "",
    }


def _build_draft_prompt(subject: str, body: str, category: str, summary: str) -> str:
    return (
        "Ti si profesionalni poslovni asistent.\n"
        "Napiši odgovor na sljedeći email na hrvatskom jeziku. Odgovor treba biti profesionalan, jasan i sadržavati sljedeći korak ako je potreban.\n\n"
        f"Kategorija: {category}\n"
        f"Sažetak: {summary}\n\n"
        f"SUBJECT:\n{subject}\n\n"
        f"BODY:\n{body}\n"
    )


def main() -> None:
    dataset = build_dataset(seed=42)

    out_dir = Path("artifacts")
    out_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    out_csv = out_dir / f"inbox_draft_eval_{timestamp}.csv"

    rows: List[Dict[str, Any]] = []

    for s in dataset:
        raw = classify_email(subject=s.subject, body=s.body)
        norm = _normalize_result(raw)

        predicted_category = (norm["category"] or "").strip()
        confidence = float(norm["confidence"])
        risk = (norm["risk"] or "").strip()
        allowed_response = (norm["allowed_response"] or "").strip()
        summary = (norm["summary"] or "").strip()

        draft_response = ""
        if allowed_response.lower() in ("draft", "full"):
            prompt = _build_draft_prompt(s.subject, s.body, predicted_category, summary)
            draft_response = generate_email_response(prompt)

        rows.append(
            {
                "id": s.id,
                "ground_truth_category": s.ground_truth_category,
                "subject": s.subject,
                "body": s.body,
                "predicted_category": predicted_category,
                "confidence": confidence,
                "risk": risk,
                "allowed_response": allowed_response,
                "summary": summary,
                "draft_response": draft_response,

                # manual evaluation fields (fill in Excel)
                "score_language_1_5": "",
                "score_tone_1_5": "",
                "score_relevance_1_5": "",
                "intervention_needed_yes_no": "",
                "evaluator_notes": "",
            }
        )

    fieldnames = list(rows[0].keys())
    with out_csv.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=fieldnames,
            delimiter=";",
            quoting=csv.QUOTE_ALL
        )
        writer.writeheader()
        writer.writerows(rows)

    print("\n=== Inbox draft evaluation dataset (N=20) ===")
    print(f"CSV saved: {out_csv}")
    print("Open CSV and fill manual scores for rows where draft_response is not empty.")
    print("Note: spam/legal_sensitive should have allowed_response='none' and empty draft_response.")


if __name__ == "__main__":
    main()