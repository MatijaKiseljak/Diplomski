# marketing/services/signals.py
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
from typing import Any, Dict, List, Optional


@dataclass
class MarketingSignals:
    top_products: List[Dict[str, Any]]
    slow_movers: List[Dict[str, Any]]
    high_stock: List[Dict[str, Any]]
    upcoming_events: List[Dict[str, Any]]


class MarketingSignalService:
    """
    MVP: mock signali + pametni kalendar (bez hardcode datuma).
    Kasnije: mock zamijeni real signalima iz Analytics modula.
    """

    @staticmethod
    def get_signals(today: Optional[date] = None, horizon_days: int = 45) -> MarketingSignals:
        today = today or date.today()

        # TODO (kasnije): zamijeni mock s real queryjima/analytics endpointom
        top_products = [
            {"sku": "LAP-001", "name": "Laptop 15.6 i5 16GB 512GB", "score": 92},
            {"sku": "MON-110", "name": "Monitor 27'' QHD", "score": 88},
        ]

        slow_movers = [
            {"sku": "PRN-020", "name": "Laserski printer", "days_no_sale": 18},
        ]

        high_stock = [
            {"sku": "ACC-777", "name": "USB-C hub", "stock": 240},
        ]

        upcoming_events = EventCalendarService.get_upcoming_events(today=today, horizon_days=horizon_days)

        return MarketingSignals(
            top_products=top_products,
            slow_movers=slow_movers,
            high_stock=high_stock,
            upcoming_events=upcoming_events,
        )


class EventCalendarService:
    """
    “Pametan” kalendar: računa datume iz godine, bez ručnog održavanja.
    Vraća evente kao listu dictova: {key, name, date, window_days(optional), tags(optional)}
    """

    @staticmethod
    def get_upcoming_events(*, today: date, horizon_days: int = 45) -> List[Dict[str, Any]]:
        end = today + timedelta(days=horizon_days)

        candidates: List[Dict[str, Any]] = []
        for year in {today.year, end.year}:
            candidates.extend(EventCalendarService._events_for_year(year))

        # filtriraj samo evente koji su u [today, end]
        out = []
        for e in candidates:
            d = e["date"]
            if today <= d <= end:
                out.append(e)

        out.sort(key=lambda x: x["date"])
        return out

    @staticmethod
    def _events_for_year(year: int) -> List[Dict[str, Any]]:
        return [
            {
                "key": "valentines",
                "name": "Valentinovo",
                "date": date(year, 2, 14),
                "tags": ["seasonal"],
            },
            {
                "key": "easter",
                "name": "Uskrs",
                "date": _calc_easter_sunday(year),
                "tags": ["seasonal"],
            },
            # Back to school nije fiksan dan – koristimo "prozor"
            # (ali radi jednostavnog filtriranja vraćamo početak prozora kao "date")
            {
                "key": "back_to_school",
                "name": "Back to school",
                "date": date(year, 8, 25),
                "window_days": 27,  # 25.8. -> oko 20.9.
                "tags": ["seasonal"],
            },
            {
                "key": "black_friday",
                "name": "Black Friday",
                "date": _calc_black_friday(year),
                "tags": ["promo", "global"],
            },
            {
                "key": "cyber_monday",
                "name": "Cyber Monday",
                "date": _calc_black_friday(year) + timedelta(days=3),
                "tags": ["promo", "global"],
            },
            {
                "key": "christmas",
                "name": "Božić",
                "date": date(year, 12, 25),
                "tags": ["seasonal"],
            },
            {
                "key": "new_year",
                "name": "Nova godina",
                "date": date(year + 1, 1, 1),  # pripada "sezoni" kraja godine
                "tags": ["seasonal"],
            },
        ]


def _calc_black_friday(year: int) -> date:
    """
    US definicija:
    Thanksgiving = 4. četvrtak u studenom.
    Black Friday = dan nakon Thanksgivinga (petak).
    """
    thanksgiving = _nth_weekday_of_month(year=year, month=11, weekday=3, n=4)  # 0=Mon ... 3=Thu
    return thanksgiving + timedelta(days=1)


def _nth_weekday_of_month(*, year: int, month: int, weekday: int, n: int) -> date:
    """
    Vrati n-ti određeni weekday u mjesecu.
    weekday: 0=Mon, 1=Tue, ... 6=Sun
    n: 1..5
    """
    first = date(year, month, 1)
    first_weekday = first.weekday()
    # koliko dana do željenog weekday-a
    delta = (weekday - first_weekday) % 7
    day = 1 + delta + (n - 1) * 7
    return date(year, month, day)


def _calc_easter_sunday(year: int) -> date:
    """
    Izračun Uskrsa (Gregorian calendar) — Anonymous Gregorian algorithm.
    Dovoljno dobro za EU/HR kalendar.
    """
    a = year % 19
    b = year // 100
    c = year % 100
    d = b // 4
    e = b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i = c // 4
    k = c % 4
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    month = (h + l - 7 * m + 114) // 31
    day = ((h + l - 7 * m + 114) % 31) + 1
    return date(year, month, day)
