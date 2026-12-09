import re

_SPLIT = re.compile(r"[|:,/; ]")


def _expand_year(year):
    if len(year) == 1:
        return "20" + year
    if len(year) == 2:
        value = int(year)
        return str(2000 + value) if value < 70 else str(1900 + value)
    return year


def luhn(number):
    total = 0
    alt = False
    for char in reversed(number):
        if char < "0" or char > "9":
            return False
        value = ord(char) - 48
        if alt:
            value *= 2
            if value > 9:
                value -= 9
        total += value
        alt = not alt
    return total % 10 == 0


def _brand(number):
    head1 = number[:1]
    head2 = number[:2]
    head4 = number[:4]
    if head1 == "4":
        return "visa"
    if head2 in ("51", "52", "53", "54", "55"):
        return "mastercard"
    if head4.isdigit() and 2221 <= int(head4) <= 2720:
        return "mastercard"
    if head2 in ("34", "37"):
        return "amex"
    if head2 == "65" or head4 in ("6011", "6511"):
        return "discover"
    if head2 in ("36", "38") or number[:3] == "300":
        return "diners"
    if head4 == "3528" or head2 == "35":
        return "jcb"
    return "unknown"


class Card:
    __slots__ = ("number", "month", "year", "cvv", "name", "raw")

    def __init__(self, number, month, year, cvv, name, raw):
        self.number = number
        self.month = month
        self.year = year
        self.cvv = cvv
        self.name = name
        self.raw = raw

    def __str__(self):
        return f"{self.number}|{self.month}|{self.year}|{self.cvv}"

    @property
    def brand(self):
        return _brand(self.number)

    @property
    def bin(self):
        return self.number[:6]

    @property
    def last4(self):
        return self.number[-4:]


def parse(raw):
    if not raw:
        return None
    text = raw.strip()
    if not text:
        return None
    parts = [p for p in _SPLIT.split(text) if p]
    if len(parts) < 3:
        return None
    digits = "".join(ch for ch in parts[0] if ch.isdigit())
    if not digits:
        return None
    if len(digits) < 12 or len(digits) > 19:
        return None
    if not luhn(digits):
        return None
    month = "".join(ch for ch in parts[1] if ch.isdigit())
    year_raw = "".join(ch for ch in parts[2] if ch.isdigit())
    if not month or not year_raw:
        return None
    month_value = int(month)
    if month_value < 1 or month_value > 12:
        return None
    month = month.zfill(2)[-2:]
    year = _expand_year(year_raw)
    if len(year) != 4:
        return None
    cvv = ""
    name = ""
    if len(parts) >= 4:
        if parts[3].isdigit() and len(parts[3]) in (3, 4):
            cvv = parts[3]
            if len(parts) >= 5:
                name = " ".join(parts[4:])
        else:
            name = " ".join(parts[3:])
    return Card(digits, month, year, cvv, name, text)


def expiry_ok(card, now_year, now_month):
    try:
        year = int(card.year)
        month = int(card.month)
    except (TypeError, ValueError):
        return False
    if year < now_year:
        return False
    if year == now_year and month < now_month:
        return False
    return year <= now_year + 20


def luhn_ok(number):
    return luhn(number)
