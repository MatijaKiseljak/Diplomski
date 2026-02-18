import csv
from pathlib import Path
from datetime import datetime
import sys
import os

# Django bootstrap
BASE_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(BASE_DIR))

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
import django
django.setup()

from api.services.ai_classifier_openai import generate_email_response


TASKS = [
    # 5 promotivnih emailova
    ("promotional_email", "Napiši promotivni email za 20% popusta na sve monitore do kraja tjedna."),
    ("promotional_email", "Napiši email kampanju za lansiranje novog gaming laptopa."),
    ("promotional_email", "Napiši B2B promotivni email za količinski popust na uredsku opremu."),
    ("promotional_email", "Napiši sezonsku promotivnu ponudu za back-to-school proizvode."),
    ("promotional_email", "Napiši email za rasprodaju zaliha SSD diskova."),

    # 5 objava za društvene mreže
    ("social_post", "Napiši LinkedIn objavu o novoj poslovnoj suradnji."),
    ("social_post", "Napiši Facebook objavu o vikend akciji."),
    ("social_post", "Napiši Instagram objavu za promociju gaming opreme."),
    ("social_post", "Napiši objavu o dolasku novih modela laptopa."),
    ("social_post", "Napiši kratku promotivnu objavu za Black Friday."),

    # 5 opisa proizvoda
    ("product_description", "Napiši opis proizvoda za Dell 27'' 4K monitor."),
    ("product_description", "Napiši opis proizvoda za poslovni laptop Lenovo ThinkPad."),
    ("product_description", "Napiši opis SSD diska 1TB NVMe."),
    ("product_description", "Napiši opis Wi-Fi 6 routera."),
    ("product_description", "Napiši opis laserskog pisača za mali ured."),
]


def main():
    out_dir = BASE_DIR / "artifacts"
    out_dir.mkdir(exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    out_file = out_dir / f"marketing_eval_{timestamp}.csv"

    rows = []

    for idx, (task_type, prompt) in enumerate(TASKS, start=1):
        response = generate_email_response(prompt)

        rows.append({
            "id": idx,
            "task_type": task_type,
            "prompt": prompt,
            "generated_content": response,
            "score_brand_alignment_1_5": "",
            "score_clarity_1_5": "",
            "score_cta_1_5": "",
            "score_accuracy_1_5": "",
            "intervention_needed_yes_no": "",
            "notes": ""
        })

    fieldnames = rows[0].keys()

    with out_file.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, delimiter=";", quoting=csv.QUOTE_ALL)
        writer.writeheader()
        writer.writerows(rows)

    print("Saved:", out_file)


if __name__ == "__main__":
    main()
