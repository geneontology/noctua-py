"""Regression checks for the GO annotation With/From field."""

import csv
import os

import pytest
from typer.testing import CliRunner

from noctua.cli import app


@pytest.mark.integration
@pytest.mark.skipif(
    os.environ.get("NOCTUA_TEST_GOLR") != "1",
    reason="set NOCTUA_TEST_GOLR=1 to query the public GOlr service",
)
@pytest.mark.parametrize(
    "args",
    [
        ["search-annotations", "--bioentity", "WB:WBGene00001744", "--go-term", "GO:0141192"],
        ["bioentity-annotations", "WB:WBGene00001744"],
        ["term-bioentities", "GO:0141192", "--no-closure", "--taxon", "NCBITaxon:6239"],
    ],
)
def test_with_from_in_cli(args):
    """Actual GOlr queries expose the reported annotation's ortholog evidence."""
    result = CliRunner().invoke(app, ["amigo", *args, "--limit", "100"])
    assert result.exit_code == 0, result.output
    lines = result.output.splitlines()
    # The first line is a result count; the remainder is the public TSV output.
    records = list(csv.DictReader(lines[1:], delimiter="\t"))
    matching = [
        row
        for row in records
        if row.get("BIOENTITY", "WB:WBGene00001744") == "WB:WBGene00001744"
        and row.get("GO_TERM", "GO:0141192") == "GO:0141192"
        and row["EVIDENCE"] == "ISS"
    ]
    assert matching, result.output
    assert matching[0]["WITH"] == "UniProtKB:P41250"


@pytest.mark.parametrize(
    "value, expected",
    [
        (None, ""),
        ("", ""),
        ([], ""),
        ("UniProtKB:P41250", "UniProtKB:P41250"),
        (["UniProtKB:P41250"], "UniProtKB:P41250"),
        (["UniProtKB:P41250", "GO:0008150"], "UniProtKB:P41250|GO:0008150"),
        (["UniProtKB:P41250,UniProtKB:P12345", "GO:0008150"], "UniProtKB:P41250,UniProtKB:P12345|GO:0008150"),
    ],
)
def test_format_with_from(value, expected):
    """Preserve existing separators and all values in multi-valued evidence."""
    from noctua.amigo import _format_evidence_with

    assert _format_evidence_with(value) == expected
