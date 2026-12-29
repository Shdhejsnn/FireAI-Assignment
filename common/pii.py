"""Replace personal data with labels, using the patterns in config.yaml."""
import re

from common.settings import SETTINGS


def mask(text: str) -> str:
    for label, pattern in SETTINGS["pii_patterns"].items():
        text = re.sub(pattern, label, text)
    return text
