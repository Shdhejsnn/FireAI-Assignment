"""Catch typing mistakes in the yearly settings files."""
from pathlib import Path

import pytest
import yaml

RULE_FILES = sorted((Path(__file__).parent.parent / "rules").glob("*.yaml"))


@pytest.fixture(params=RULE_FILES, ids=lambda path: path.stem)
def rules(request):
    return yaml.safe_load(request.param.read_text())


def test_slabs_go_up_and_the_last_one_has_no_end(rules):
    for regime in rules["regimes"].values():
        for row in regime["slabs"]["by_age"]:
            limits = [band["upto"] for band in row["bands"]]
            assert limits[-1] is None
            assert limits[:-1] == sorted(set(limits[:-1]))


def test_every_allowed_claim_is_defined(rules):
    for regime in rules["regimes"].values():
        for name in regime["allowed_claims"]:
            assert name in rules["claims"]


def test_every_claim_names_its_law(rules):
    for claim in rules["claims"].values():
        assert claim["clause"]
