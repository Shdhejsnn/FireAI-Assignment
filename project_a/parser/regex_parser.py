"""A cheap reader without Gemini: looks for a keyword near a number. Used only for comparison."""
import re

from project_a.parser.facts import NUMBER, PERIOD_WORDS, Fact, numbers_in

KEYWORDS = {
    "salary": r"salary|gross|earn|package|lpa|make",
    "basic": r"basic",
    "hra_received": r"hra",
    "rent_paid": r"rent|kiraya",
    "80C": r"ppf|epf|elss|lic|80c",
    "80CCD(1B)": r"nps",
    "80D_self": r"insurance|mediclaim",
    "24(b)": r"loan",
}
AGE = re.compile(r"(?:age|aged|umar|i'm|i am)\D{0,8}(\d{2})\b|\b(\d{2})\s*(?:years?|yrs?|saal ka|ka ho)", re.I)
CITY = re.compile(r"\b(delhi|mumbai|kolkata|chennai|pune|bengaluru|hyderabad|jaipur|noida)\b", re.I)


def extract(message: str) -> list[Fact]:
    facts = []
    if age := AGE.search(message):
        facts.append(Fact(name="age", number=int(age[1] or age[2]), quote=age[0]))
    if city := CITY.search(message):
        facts.append(Fact(name="city", text=city[0], quote=city[0]))
    for part in re.split(r"[,.;]\s|\band\b|\baur\b|\n", message):       # one clause at a time
        amount = NUMBER.search(part)
        for name, words in KEYWORDS.items():
            if re.search(rf"\b({words})\b", part, re.I):
                period = next((p for p, word in PERIOD_WORDS.items() if word.search(part)), "not_said")
                number = numbers_in(amount[0])[0] if amount else None
                facts.append(Fact(name=name, number=number, period=period, quote=part))
                break
    return facts
