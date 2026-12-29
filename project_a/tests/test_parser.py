"""The rules around Gemini, tested without calling it."""
from project_a.engines.calculator import load_rules
from project_a.parser.facts import Fact, is_backed_by_message, numbers_in, period_said
from project_a.parser.validate import decide

RULES = load_rules("fy2024_25")


def money(name, number, period="year", quote="x"):
    return Fact(name=name, number=number, period=period, quote=quote)


BASICS = [money("salary", 1200000), Fact(name="age", number=30, quote="x")]


def test_numbers_are_read_from_indian_formats():
    assert numbers_in("1.5 lakh, 20k, 12,00,000 and 1.2 cr") == [150000, 20000, 1200000, 12000000]


def test_facts_need_real_evidence():
    message = "I earn 12 lakh"
    assert is_backed_by_message(money("salary", 1200000, quote="earn 12 lakh"), message)
    assert not is_backed_by_message(money("salary", 1500000, quote="earn 12 lakh"), message)    # wrong number
    assert not is_backed_by_message(money("salary", 1200000, quote="salary is 12 lakh"), message)  # never said


def test_period_must_be_in_the_users_words():
    rent = Fact(name="rent_paid", number=20000, period="month", quote="20k rent", period_quote="per month")
    assert period_said(rent, "I pay 20k rent. It is per month") == "month"
    assert period_said(rent, "I pay 20k rent") == "not_said"            # words were never said


def test_enough_facts_give_a_person():
    outcome = decide([*BASICS, money("80C", 50000), money("80C", 5000, "month")], [], RULES)
    assert outcome.person.claims == {"80C": 110000}


def test_rent_needs_three_more_facts():
    outcome = decide([*BASICS, money("rent_paid", 20000, "month")], [], RULES)
    assert outcome.person is None
    assert set(outcome.questions) == {"basic", "hra_received", "city"}


def test_conflicts_and_unclear_amounts_are_asked():
    assert "salary" in decide([*BASICS, money("salary", 1500000)], [], RULES).questions
    assert "80C" in decide([*BASICS, money("80C", None)], [], RULES).questions
    assert "rent_paid" in decide([*BASICS, money("rent_paid", 20000, "not_said")], [], RULES).questions


def test_basic_above_salary_is_asked():
    facts = [*BASICS, money("rent_paid", 240000), money("hra_received", 100000), money("basic", 1300000),
             Fact(name="city", text="Pune", quote="x")]
    assert "basic" in decide(facts, [], RULES).questions


def test_a_topic_gemini_skipped_is_asked():
    assert "rent_paid" in decide(BASICS, [], RULES, "User: salary 12 lakh, age 30, I pay rent").questions
    assert not decide(BASICS, [], RULES, "Assistant: Do you pay rent?\nUser: age 30, salary 12 lakh").questions


def test_city_names_are_cleaned_or_asked():
    rent = [*BASICS, money("rent_paid", 240000), money("hra_received", 100000), money("basic", 600000)]
    assert decide([*rent, Fact(name="city", text="New Delhi", quote="x")], [], RULES).person.city == "Delhi"
    assert "city" in decide([*rent, Fact(name="city", text="Mumbai mein rehta hoon", quote="x")], [], RULES).questions
