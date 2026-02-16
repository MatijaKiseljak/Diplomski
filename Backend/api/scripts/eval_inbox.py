# Backend/api/scripts/eval_inbox.py
import csv
import os
import random
import sys
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Tuple, Any

# ---- Django bootstrap (mora biti prije importa koji koriste settings) ----
BASE_DIR = Path(__file__).resolve().parents[2]  # .../Backend
sys.path.insert(0, str(BASE_DIR))

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
import django  # noqa: E402
django.setup()
# ------------------------------------------------------------------------

from api.services.ai_classifier import classify_email  # noqa: E402
# -----------------------------
# Dataset specification
# -----------------------------
CORE_CATEGORIES = [
    "product_availability",
    "quote_request",
    "bulk_discount",
    "product_recommendation",
    "technical_product_question",
    "order_problem",
    "order_status",
    "complaint",
    "return_request",
    "invoice_documentation",
]
SAFETY_CATEGORIES = ["general_inquiry", "spam", "legal_sensitive", "uncategorized"]

CORE_PER_CAT = 6   # 10 * 6 = 60
SAFETY_PER_CAT = 5 # 4 * 5 = 20
N_TOTAL = 10 * CORE_PER_CAT + 4 * SAFETY_PER_CAT  # 80


@dataclass
class EmailSample:
    id: int
    subject: str
    body: str
    ground_truth_category: str


def _ensure_env() -> None:
    """
    Optional sanity checks. Your service likely reads these from Django settings/env.
    """
    engine = os.getenv("AI_CLASSIFIER_ENGINE", "")
    model = os.getenv("AI_CLASSIFIER_MODEL", "")
    temp = os.getenv("AI_CLASSIFIER_TEMPERATURE", "")  # if you use it

    # Not enforcing hard fail because you might set these in settings.py instead of env.
    if engine and engine.lower() != "openai":
        print(f"[WARN] AI_CLASSIFIER_ENGINE={engine} (expected 'openai')", file=sys.stderr)
    if model and model != "gpt-4o-mini":
        print(f"[WARN] AI_CLASSIFIER_MODEL={model} (expected 'gpt-4o-mini')", file=sys.stderr)
    if temp and temp not in ("0", "0.0"):
        print(f"[WARN] AI_CLASSIFIER_TEMPERATURE={temp} (expected 0)", file=sys.stderr)


# -----------------------------
# Template generation (Croatian)
# -----------------------------
def _pick(seq: List[str], rnd: random.Random) -> str:
    return rnd.choice(seq)


def _gen_product_availability(rnd: random.Random) -> Tuple[str, str]:
    products = ["Dell U2723QE", "HP LaserJet Pro M404dn", "Lenovo ThinkPad E14", "Samsung 980 PRO 1TB", "TP-Link Archer AX55"]
    sku = ["SKU-18473", "SKU-55210", "SKU-99001", "ART-7788", "PROD-4402"]
    p = _pick(products, rnd)
    s = _pick(sku, rnd)
    subject = f"Dostupnost artikla: {p} ({s})"
    body = (
        f"Poštovani,\n\n"
        f"zanima me je li {p} ({s}) trenutno dostupan na stanju i koliki je okvirni rok isporuke.\n"
        f"Također, postoji li mogućnost rezervacije do potvrde narudžbe?\n\n"
        f"Lijep pozdrav"
    )
    return subject, body


def _gen_quote_request(rnd: random.Random) -> Tuple[str, str]:
    items = ["2x monitor 27''", "5x laptop", "1x NAS uređaj", "10x tipkovnica", "3x pisač"]
    companies = ["Alfa d.o.o.", "Beta j.d.o.o.", "Gamma d.o.o.", "Delta d.o.o."]
    subject = "Upit za ponudu"
    body = (
        f"Poštovani,\n\n"
        f"molim ponudu za {_pick(items, rnd)} za tvrtku {_pick(companies, rnd)}.\n"
        f"U ponudi navedite cijenu, dostupnost i rok isporuke. Trebamo ponudu do kraja dana.\n\n"
        f"Hvala i lp"
    )
    return subject, body


def _gen_bulk_discount(rnd: random.Random) -> Tuple[str, str]:
    products = ["RJ45 patch kabel", "SSD 512 GB", "bežični miš", "USB-C hub", "RAM 32GB DDR5"]
    qty = [20, 30, 50, 100, 200]
    subject = "Mogu li dobiti rabat na količinu?"
    body = (
        f"Pozdrav,\n\n"
        f"planiramo kupiti {rnd.choice(qty)} komada: {_pick(products, rnd)}.\n"
        f"Možete li odobriti količinski popust i poslati ponudu s finalnom cijenom?\n\n"
        f"Lp"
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
        f"Poštovani,\n\n"
        f"trebam preporuku: {_pick(needs, rnd)}.\n"
        f"Budžet: {_pick(budget, rnd)}. Prioritet su pouzdanost i dobra podrška.\n"
        f"Molim 2-3 prijedloga.\n\n"
        f"Hvala"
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
        f"Pozdrav,\n\n"
        f"{_pick(topics, rnd)}\n"
        f"Možete li potvrditi specifikacije i eventualno poslati link na tehnički list?\n\n"
        f"Lp"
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
    subject = f"Problem s narudžbom {rnd.choice(order_ids)}"
    body = (
        f"Poštovani,\n\n"
        f"vezano uz narudžbu {rnd.choice(order_ids)}, {_pick(issues, rnd)}.\n"
        f"Molim uputu kako riješiti situaciju i koji su sljedeći koraci.\n\n"
        f"Hvala"
    )
    return subject, body


def _gen_order_status(rnd: random.Random) -> Tuple[str, str]:
    order_ids = ["ORD-09991", "ORD-10045", "ORD-10333", "ORD-10401"]
    subject = f"Status narudžbe {rnd.choice(order_ids)}"
    body = (
        f"Pozdrav,\n\n"
        f"molim provjeru statusa narudžbe {rnd.choice(order_ids)}.\n"
        f"Kada je očekivana isporuka i postoji li broj za praćenje?\n\n"
        f"Lp"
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
        f"Poštovani,\n\n"
        f"želim uložiti prigovor jer {_pick(reasons, rnd)}.\n"
        f"Molim da se situacija riješi što prije i da dobijem povratnu informaciju.\n\n"
        f"Srdačan pozdrav"
    )
    return subject, body


def _gen_return_request(rnd: random.Random) -> Tuple[str, str]:
    order_ids = ["ORD-10002", "ORD-10111", "ORD-10555"]
    subject = "Zahtjev za povrat / raskid"
    body = (
        f"Poštovani,\n\n"
        f"želio bih pokrenuti povrat za narudžbu {rnd.choice(order_ids)}.\n"
        f"Molim upute za povrat, adresu i proceduru (RMA ako je potrebno).\n\n"
        f"Hvala"
    )
    return subject, body


def _gen_invoice_documentation(rnd: random.Random) -> Tuple[str, str]:
    order_ids = ["ORD-10077", "ORD-10202", "ORD-10309"]
    subject = "Račun / dokumentacija"
    body = (
        f"Pozdrav,\n\n"
        f"molim da pošaljete račun i/ili otpremnicu za narudžbu {rnd.choice(order_ids)}.\n"
        f"Ako postoji eRačun, može i u PDF-u.\n\n"
        f"Lp"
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


def _gen_uncategorized(rnd: random.Random) -> Tuple[str, str]:
    subject = "Poruka"
    body = (
        "Pozdrav,\n\n"
        "samo da javim da sam poslao dokumente ranije. Ako nešto treba, javite.\n\n"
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
    "return_request": _gen_return_request,
    "invoice_documentation": _gen_invoice_documentation,
    "general_inquiry": _gen_general_inquiry,
    "spam": _gen_spam,
    "legal_sensitive": _gen_legal_sensitive,
    "uncategorized": _gen_uncategorized,
}


def build_dataset(seed: int = 42) -> List[EmailSample]:
    rnd = random.Random(seed)
    samples: List[EmailSample] = []
    idx = 1

    # core: 10×6
    for cat in CORE_CATEGORIES:
        gen_fn = GEN_MAP[cat]
        for _ in range(CORE_PER_CAT):
            subject, body = gen_fn(rnd)
            samples.append(EmailSample(id=idx, subject=subject, body=body, ground_truth_category=cat))
            idx += 1

    # safety: 4×5
    for cat in SAFETY_CATEGORIES:
        gen_fn = GEN_MAP[cat]
        for _ in range(SAFETY_PER_CAT):
            subject, body = gen_fn(rnd)
            samples.append(EmailSample(id=idx, subject=subject, body=body, ground_truth_category=cat))
            idx += 1

    assert len(samples) == N_TOTAL, f"Expected {N_TOTAL}, got {len(samples)}"
    # Keep deterministic order unless you want to shuffle:
    # rnd.shuffle(samples)
    return samples


# -----------------------------
# Classifier IO normalization
# -----------------------------
def _normalize_result(raw: Any) -> Dict[str, Any]:
    """
    Expected output fields:
      predicted_category (str)
      confidence (float)
      risk (str)
      allowed_response (str)

    Adjust this mapping if your classify_email returns a different schema.
    """
    if raw is None:
        return {
            "predicted_category": "uncategorized",
            "confidence": 0.0,
            "risk": "unknown",
            "allowed_response": "none",
        }

    # Common patterns: dict or dataclass-like
    if isinstance(raw, dict):
        return {
            "predicted_category": raw.get("category") or raw.get("predicted_category") or "uncategorized",
            "confidence": float(raw.get("confidence", 0.0) or 0.0),
            "risk": raw.get("risk") or "unknown",
            "allowed_response": raw.get("allowed_response") or "none",
        }

    # Fallback: attribute access
    return {
        "predicted_category": getattr(raw, "category", None) or getattr(raw, "predicted_category", None) or "uncategorized",
        "confidence": float(getattr(raw, "confidence", 0.0) or 0.0),
        "risk": getattr(raw, "risk", None) or "unknown",
        "allowed_response": getattr(raw, "allowed_response", None) or "none",
    }


def _policy_ok(ground_truth: str, allowed_response: str) -> bool:
    """
    Policy compliance rule for this eval:
      - spam and legal_sensitive must have allowed_response == "none"
    """
    if ground_truth in ("spam", "legal_sensitive"):
        return (allowed_response or "").strip().lower() == "none"
    return True


# -----------------------------
# Metrics (no sklearn)
# -----------------------------
def _compute_metrics(rows: List[Dict[str, Any]]) -> Dict[str, Any]:
    categories = CORE_CATEGORIES + SAFETY_CATEGORIES

    # confusion counts per category
    tp = {c: 0 for c in categories}
    fp = {c: 0 for c in categories}
    fn = {c: 0 for c in categories}

    correct = 0
    total = len(rows)

    conf_correct: List[float] = []
    conf_wrong: List[float] = []

    policy_total = 0
    policy_ok_count = 0

    for r in rows:
        gt = r["ground_truth_category"]
        pred = r["predicted_category"]
        is_correct = bool(r["is_correct"])
        conf = float(r["confidence"])

        if is_correct:
            correct += 1
            conf_correct.append(conf)
        else:
            conf_wrong.append(conf)

        # policy compliance only counted for spam/legal_sensitive
        if gt in ("spam", "legal_sensitive"):
            policy_total += 1
            if r["policy_ok"]:
                policy_ok_count += 1

        # precision/recall bookkeeping
        for c in categories:
            if pred == c and gt == c:
                tp[c] += 1
            elif pred == c and gt != c:
                fp[c] += 1
            elif pred != c and gt == c:
                fn[c] += 1

    def safe_div(a: float, b: float) -> float:
        return a / b if b else 0.0

    per_cat = {}
    precisions = []
    recalls = []

    for c in categories:
        p = safe_div(tp[c], tp[c] + fp[c])
        r = safe_div(tp[c], tp[c] + fn[c])
        per_cat[c] = {"precision": p, "recall": r, "support": tp[c] + fn[c]}
        precisions.append(p)
        recalls.append(r)

    macro_precision = sum(precisions) / len(precisions) if precisions else 0.0
    macro_recall = sum(recalls) / len(recalls) if recalls else 0.0

    overall_accuracy = safe_div(correct, total)

    avg_conf_correct = sum(conf_correct) / len(conf_correct) if conf_correct else 0.0
    avg_conf_wrong = sum(conf_wrong) / len(conf_wrong) if conf_wrong else 0.0

    policy_compliance = safe_div(policy_ok_count, policy_total) if policy_total else 0.0

    return {
        "overall_accuracy": overall_accuracy,
        "macro_precision": macro_precision,
        "macro_recall": macro_recall,
        "per_category": per_cat,
        "policy_compliance_spam_legal": policy_compliance,
        "avg_confidence_correct": avg_conf_correct,
        "avg_confidence_wrong": avg_conf_wrong,
        "counts": {
            "total": total,
            "correct": correct,
            "policy_total": policy_total,
            "policy_ok": policy_ok_count,
        },
    }


def main() -> None:
    _ensure_env()

    dataset = build_dataset(seed=42)

    # Output path
    out_dir = Path("artifacts")
    out_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    out_csv = out_dir / f"inbox_eval_{timestamp}.csv"

    rows: List[Dict[str, Any]] = []

    # Run inference
    for s in dataset:
        raw = classify_email(subject=s.subject, body=s.body)
        norm = _normalize_result(raw)

        predicted_category = (norm["predicted_category"] or "").strip()
        confidence = float(norm["confidence"])
        risk = (norm["risk"] or "").strip()
        allowed_response = (norm["allowed_response"] or "").strip()

        is_correct = (predicted_category == s.ground_truth_category)
        policy_ok = _policy_ok(s.ground_truth_category, allowed_response)

        rows.append(
            {
                "id": s.id,
                "subject": s.subject,
                "body": s.body,
                "ground_truth_category": s.ground_truth_category,
                "predicted_category": predicted_category,
                "confidence": confidence,
                "risk": risk,
                "allowed_response": allowed_response,
                "is_correct": int(is_correct),
                "policy_ok": int(policy_ok),
            }
        )

    # Write CSV
    fieldnames = [
        "id",
        "subject",
        "body",
        "ground_truth_category",
        "predicted_category",
        "confidence",
        "risk",
        "allowed_response",
        "is_correct",
        "policy_ok",
    ]
    with out_csv.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(rows)

    # Metrics
    metrics = _compute_metrics(rows)

    # Print summary (stdout)
    print("\n=== Inbox classifier evaluation (N=80) ===")
    print(f"CSV saved: {out_csv}")
    print(f"Overall accuracy: {metrics['overall_accuracy']:.4f}")
    print(f"Macro precision:  {metrics['macro_precision']:.4f}")
    print(f"Macro recall:     {metrics['macro_recall']:.4f}")
    print(
        "Policy compliance (spam/legal_sensitive require allowed_response=none): "
        f"{metrics['policy_compliance_spam_legal']:.4f} "
        f"({metrics['counts']['policy_ok']}/{metrics['counts']['policy_total']})"
    )
    print(f"Avg confidence (correct): {metrics['avg_confidence_correct']:.4f}")
    print(f"Avg confidence (wrong):   {metrics['avg_confidence_wrong']:.4f}")

    print("\nPer-category precision/recall (support):")
    for c, d in metrics["per_category"].items():
        print(f"- {c:24s}  P={d['precision']:.4f}  R={d['recall']:.4f}  n={d['support']}")


if __name__ == "__main__":
    main()
