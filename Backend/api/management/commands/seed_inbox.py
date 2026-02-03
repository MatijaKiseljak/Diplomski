import random
from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from api.models import Email, EmailStatus, EmailPriority


class Command(BaseCommand):
    help = "Seed DB with incoming emails only (no drafts)."

    def add_arguments(self, parser):
        parser.add_argument("--n", type=int, default=30, help="How many emails to create (default: 30).")
        parser.add_argument("--clear", action="store_true", help="Delete existing Email records before seeding.")

    def handle(self, *args, **options):
        n = options["n"]
        clear = options["clear"]

        if clear:
            Email.objects.all().delete()
            self.stdout.write(self.style.WARNING("Cleared existing Email records."))

        now = timezone.now()

        senders = [
            "ana.horvat@example.com",
            "ivan.kovac@example.com",
            "marija.babic@example.com",
            "petar.novak@example.com",
            "support@client-company.com",
        ]
        recipients = [
            "inbox@your-company.com",
            "sales@your-company.com",
            "support@your-company.com",
        ]

        subjects = [
            "Upit za ponudu – laptop",
            "Problem s narudžbom #{}",
            "Reklamacija – monitor",
            "Pitanje oko računa #{}",
            "Zahtjev za dostavu – Zagreb",
        ]

        bodies = [
            "Pozdrav,\n\nMolim informaciju o dostupnosti i cijeni.\n\nHvala,\n{}",
            "Dobar dan,\n\nImam problem s narudžbom. Molim provjeru.\n\nLijep pozdrav,\n{}",
            "Pozdrav,\n\nMožete li poslati ponudu?\n\nHvala,\n{}",
        ]

        names = ["Ana", "Ivan", "Marija", "Petar", "Karla", "Marko"]

        created = 0

        for _ in range(n):
            name = random.choice(names)
            subject = random.choice(subjects).format(random.randint(10000, 99999))
            body = random.choice(bodies).format(name)

            received_at = now - timedelta(
                days=random.randint(0, 7),
                hours=random.randint(0, 23),
                minutes=random.randint(0, 59),
            )

            Email.objects.create(
                sender_email=random.choice(senders),
                recepient_email=random.choice(recipients),
                subject=subject,
                body=body,
                received_at=received_at,
                status=EmailStatus.NEW,
                priority=random.choice([EmailPriority.LOW, EmailPriority.NORMAL, EmailPriority.HIGH]),
            )
            created += 1

        self.stdout.write(self.style.SUCCESS(f"Created incoming emails: {created}"))
