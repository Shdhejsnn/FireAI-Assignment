"""Describe yourself in plain language and get your tax. Run: .venv/bin/python -m project_a.ask"""
from common.settings import SETTINGS
from project_a.engines.calculator import calculate, load_rules
from project_a.explain import explain
from project_a.parser.extract import extract
from project_a.parser.validate import decide


def main():
    rules = load_rules(SETTINGS["tax_year"])
    print(f"Income tax for FY {rules['year']}. Tell me about your salary, age, rent and savings.")
    conversation = "User: " + input("You: ")
    while True:
        facts, doubtful, reply = extract(conversation)
        if reply.data is None:
            print("Sorry, I could not read that. Please try again in other words.")
            conversation = "User: " + input("You: ")
            continue
        outcome = decide(facts, doubtful, rules, conversation)
        if outcome.person:
            break
        questions = " ".join(outcome.questions.values())
        print("Assistant:", questions)
        conversation += f"\nAssistant: {questions}\nUser: " + input("You: ")
    print(explain(calculate(outcome.person, rules)))
    for note in outcome.notes:
        print("Note:", note)


if __name__ == "__main__":
    main()
