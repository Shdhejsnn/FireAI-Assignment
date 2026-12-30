"""Reproduce every reported number. Saved Gemini replies are used, so no key is needed."""
from project_a import evaluate, evaluate_change, evaluate_parser
from project_b import evaluate as evaluate_b
from project_b import evaluate_pipeline
from project_b import profile_raw

if __name__ == "__main__":
    evaluate.main()
    evaluate_change.main()
    evaluate_parser.main()
    profile_raw.main()
    evaluate_b.main()
    evaluate_pipeline.main()
