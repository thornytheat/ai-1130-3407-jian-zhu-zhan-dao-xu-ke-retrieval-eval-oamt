from copy import deepcopy

import pytest

from permit_relevance.ranked_permits.contracts import StageInputError
from permit_relevance.ranked_permits.service import execute, inspect, schema
from conftest import value_at


DOCUMENT = {
    "rankings": [
        {"query": "kerb", "docs": ["A", "B"]},
        {"query": "lane", "docs": ["C", "X"]},
    ],
    "gold": [
        {"query": "kerb", "district": "north", "grades": {"A": 3, "B": 1}},
        {"query": "lane", "district": "waterfront", "grades": {"C": 3}},
    ],
    "depth": 2,
}


@pytest.fixture
def inputs():
    return deepcopy(DOCUMENT)


def test_ranked_permits_reconciles_reference_document(inputs):
    data = execute(inputs)
    assert value_at(data, "aligned.0.docs") == ["A", "B"]
    assert value_at(data, "missing_rankings") == []
    recorded = inspect(inputs)
    assert recorded["data"] == data
    assert recorded["observations"]


def test_duplicate_page_ids_do_not_consume_at_k(inputs):
    change = {"rankings": [{"query": "kerb", "docs": ["A", "A", "B"]}]}
    inputs.update(change)
    data = execute(inputs)
    assert value_at(data, "aligned.0.docs") == ["A", "B"]
    assert value_at(data, "missing_rankings") == ["lane"]
    reviewed = inspect(inputs)
    assert reviewed["data"] == data
    assert reviewed["outputs"] == sorted(data)


def test_submitted_empty_is_distinct_from_missing(inputs):
    change = {"rankings": [{"query": "kerb", "docs": []}]}
    inputs.update(change)
    data = execute(inputs)
    assert value_at(data, "aligned.0.submitted") == True
    assert value_at(data, "aligned.1.submitted") == False
    reviewed = inspect(inputs)
    assert reviewed["data"] == data
    assert reviewed["outputs"] == sorted(data)


def test_unknown_query_excluded_from_metrics(inputs):
    change = {"rankings": [{"query": "something", "docs": ["A"]}]}
    inputs.update(change)
    data = execute(inputs)
    assert value_at(data, "unknown_rankings") == ["something"]
    reviewed = inspect(inputs)
    assert reviewed["data"] == data
    assert reviewed["outputs"] == sorted(data)


def test_missing_rankings_is_a_contract_failure(inputs):
    inputs.pop("rankings")
    with pytest.raises(StageInputError) as invalid:
        execute(inputs)
    assert invalid.value.stage == "ranked_permits"
    assert invalid.value.fields == [{"field": "rankings", "kind": "missing"}]
    assert "rankings" in schema()["required"]


def test_reinspection_preserves_the_original_document(inputs):
    original = deepcopy(inputs)
    first = inspect(inputs)
    reordered = dict(reversed(tuple(inputs.items())))
    second = inspect({**reordered, "unrelated_document_reference": "R-extern"})
    assert first == second
    assert inputs == original
    assert len(first["input_sha256"]) == 64
    assert len(first["output_sha256"]) == 64


def test_result_edits_do_not_contaminate_a_second_review(inputs):
    prior = inspect(inputs)
    expected = deepcopy(prior)
    prior["data"].clear()
    prior["observations"].clear()
    assert inspect(inputs) == expected
    assert set(expected["inputs"]) == inputs.keys()
