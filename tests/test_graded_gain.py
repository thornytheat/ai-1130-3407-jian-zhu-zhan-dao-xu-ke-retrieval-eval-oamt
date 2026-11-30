from copy import deepcopy

import pytest

from permit_relevance.graded_gain.contracts import StageInputError
from permit_relevance.graded_gain.service import execute, inspect, schema
from conftest import value_at


DOCUMENT = {
    "aligned": [
        {
            "district": "north",
            "grades": {"A": 3, "B": 1},
            "query": "kerb",
            "docs": ["A", "B"],
            "submitted": True,
        },
        {
            "district": "waterfront",
            "grades": {"C": 3},
            "query": "lane",
            "docs": ["C", "X"],
            "submitted": True,
        },
    ],
    "depth": 2,
}


@pytest.fixture
def inputs():
    return deepcopy(DOCUMENT)


def test_graded_gain_reconciles_reference_document(inputs):
    data = execute(inputs)
    assert value_at(data, "metrics.0.ndcg") == 1.0
    assert value_at(data, "metrics.1.unknown") == 1
    recorded = inspect(inputs)
    assert recorded["data"] == data
    assert recorded["observations"]


def test_no_positive_judgment_is_unmeasurable_not_perfect(inputs):
    change = {
        "aligned": [
            {
                "query": "q",
                "district": "north",
                "grades": {"X": 0},
                "docs": ["X"],
                "submitted": True,
            }
        ]
    }
    inputs.update(change)
    data = execute(inputs)
    assert value_at(data, "metrics.0.ndcg") == None
    assert value_at(data, "metrics.0.unknown") == 0
    reviewed = inspect(inputs)
    assert reviewed["data"] == data
    assert reviewed["outputs"] == sorted(data)


def test_rank_discount_penalizes_hidden_relevant_doc(inputs):
    change = {
        "aligned": [
            {
                "query": "q",
                "district": "north",
                "grades": {"A": 3},
                "docs": ["X", "A"],
                "submitted": True,
            }
        ]
    }
    inputs.update(change)
    data = execute(inputs)
    assert value_at(data, "metrics.0.ndcg") == 0.63093
    reviewed = inspect(inputs)
    assert reviewed["data"] == data
    assert reviewed["outputs"] == sorted(data)


def test_no_scored_queries_yields_no_metrics(inputs):
    change = {"aligned": []}
    inputs.update(change)
    data = execute(inputs)
    assert value_at(data, "metrics") == []
    reviewed = inspect(inputs)
    assert reviewed["data"] == data
    assert reviewed["outputs"] == sorted(data)


def test_missing_aligned_is_a_contract_failure(inputs):
    inputs.pop("aligned")
    with pytest.raises(StageInputError) as invalid:
        execute(inputs)
    assert invalid.value.stage == "graded_gain"
    assert invalid.value.fields == [{"field": "aligned", "kind": "missing"}]
    assert "aligned" in schema()["required"]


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
