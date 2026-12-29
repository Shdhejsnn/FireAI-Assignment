"""Reproduce every reported number. Saved Gemini replies are used, so no key is needed."""
from project_a import evaluate, evaluate_parser

if __name__ == "__main__":
    evaluate.main()
    evaluate_parser.main()
