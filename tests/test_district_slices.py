from copy import deepcopy

import pytest

from permit_relevance.district_slices.contracts import StageInputError
from permit_relevance.district_slices.service import execute, inspect, schema
from conftest import value_at


DOCUMENT = {
    "metrics": [
        {
            "query": "kerb",
            "district": "north",
            "ndcg": 1.0,
            "unknown": 0,
            "submitted": True,
        },
        {
            "query": "lane",
            "district": "waterfront",
            "ndcg": 1.0,
            "unknown": 1,
            "submitted": True,
        },
    ],
    "floor": 0.8,
    "min_queries": 1,
}


@pytest.fixture
def inputs():
    return deepcopy(DOCUMENT)


def test_district_slices_reconciles_reference_document(inputs):
    data = execute(inputs)
    assert value_at(data, "districts.0.status") == "pass"
    assert value_at(data, "districts.1.district") == "waterfront"
    assert value_at(data, "districts.1.ndcg") == 1.0
    recorded = inspect(inputs)
    assert recorded["data"] == data
    assert recorded["observations"]


def test_small_slice_cannot_borrow_support(inputs):
    change = {"min_queries": 2}
    inputs.update(change)
    data = execute(inputs)
    assert value_at(data, "districts.0.status") == "needs-labels"
    assert value_at(data, "districts.1.status") == "needs-labels"
    reviewed = inspect(inputs)
    assert reviewed["data"] == data
    assert reviewed["outputs"] == sorted(data)


def test_no_metrics_yields_no_default_pass(inputs):
    change = {"metrics": []}
    inputs.update(change)
    data = execute(inputs)
    assert value_at(data, "districts") == []
    reviewed = inspect(inputs)
    assert reviewed["data"] == data
    assert reviewed["outputs"] == sorted(data)


def test_missing_ranking_prevents_good_slice_from_passing(inputs):
    change = {
        "metrics": [
            {
                "query": "q",
                "district": "north",
                "ndcg": 1.0,
                "unknown": 0,
                "submitted": False,
            }
        ]
    }
    inputs.update(change)
    data = execute(inputs)
    assert value_at(data, "districts.0.status") == "needs-labels"
    assert value_at(data, "districts.0.ndcg") == None
    reviewed = inspect(inputs)
    assert reviewed["data"] == data
    assert reviewed["outputs"] == sorted(data)


def test_missing_metrics_is_a_contract_failure(inputs):
    inputs.pop("metrics")
    with pytest.raises(StageInputError) as invalid:
        execute(inputs)
    assert invalid.value.stage == "district_slices"
    assert invalid.value.fields == [{"field": "metrics", "kind": "missing"}]
    assert "metrics" in schema()["required"]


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
