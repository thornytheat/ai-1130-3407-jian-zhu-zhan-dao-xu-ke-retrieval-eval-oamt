from copy import deepcopy

import pytest

from permit_relevance.promotion_vote.contracts import StageInputError
from permit_relevance.promotion_vote.service import execute, inspect, schema
from conftest import value_at


DOCUMENT = {
    "districts": [
        {"district": "north", "scored": 1, "queries": 1, "ndcg": 1.0, "status": "pass"},
        {
            "district": "waterfront",
            "scored": 1,
            "queries": 1,
            "ndcg": 1.0,
            "status": "pass",
        },
    ],
    "disagreements": [],
    "version": "permits-2026.11",
}


@pytest.fixture
def inputs():
    return deepcopy(DOCUMENT)


def test_promotion_vote_reconciles_reference_document(inputs):
    data = execute(inputs)
    assert value_at(data, "decision") == "promote"
    assert value_at(data, "handoff.keep_previous") == False
    assert value_at(data, "blockers") == []
    recorded = inspect(inputs)
    assert recorded["data"] == data
    assert recorded["observations"]


def test_weakest_district_vetoes_promotion(inputs):
    change = {
        "districts": [
            {
                "district": "north",
                "scored": 9,
                "queries": 9,
                "ndcg": 1.0,
                "status": "pass",
            },
            {
                "district": "waterfront",
                "scored": 1,
                "queries": 1,
                "ndcg": 0.5,
                "status": "below-floor",
            },
        ]
    }
    inputs.update(change)
    data = execute(inputs)
    assert value_at(data, "decision") == "hold-version"
    assert value_at(data, "blockers.0.district") == "waterfront"
    reviewed = inspect(inputs)
    assert reviewed["data"] == data
    assert reviewed["outputs"] == sorted(data)


def test_no_districts_is_not_a_vacuous_pass(inputs):
    change = {"districts": []}
    inputs.update(change)
    data = execute(inputs)
    assert value_at(data, "decision") == "hold-version"
    assert value_at(data, "reason") == "no-gold-slice"
    reviewed = inspect(inputs)
    assert reviewed["data"] == data
    assert reviewed["outputs"] == sorted(data)


def test_label_dispute_is_a_separate_gate(inputs):
    change = {"disagreements": [{"query": "kerb", "doc": "A"}]}
    inputs.update(change)
    data = execute(inputs)
    assert value_at(data, "decision") == "hold-version"
    assert value_at(data, "reason") == "unresolved-judgments"
    reviewed = inspect(inputs)
    assert reviewed["data"] == data
    assert reviewed["outputs"] == sorted(data)


def test_missing_districts_is_a_contract_failure(inputs):
    inputs.pop("districts")
    with pytest.raises(StageInputError) as invalid:
        execute(inputs)
    assert invalid.value.stage == "promotion_vote"
    assert invalid.value.fields == [{"field": "districts", "kind": "missing"}]
    assert "districts" in schema()["required"]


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
