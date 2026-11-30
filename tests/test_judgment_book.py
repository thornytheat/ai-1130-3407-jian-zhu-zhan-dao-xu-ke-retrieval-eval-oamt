from copy import deepcopy

import pytest

from permit_relevance.judgment_book.contracts import StageInputError
from permit_relevance.judgment_book.service import execute, inspect, schema
from conftest import value_at


DOCUMENT = {
    "labels": [
        {"query": "kerb", "district": "north", "doc": "A", "grade": 3},
        {"query": "kerb", "district": "north", "doc": "B", "grade": 1},
        {"query": "lane", "district": "waterfront", "doc": "C", "grade": 3},
    ]
}


@pytest.fixture
def inputs():
    return deepcopy(DOCUMENT)


def test_judgment_book_reconciles_reference_document(inputs):
    data = execute(inputs)
    assert value_at(data, "gold.0.grades.A") == 3
    assert value_at(data, "gold.1.district") == "waterfront"
    assert value_at(data, "disagreements") == []
    recorded = inspect(inputs)
    assert recorded["data"] == data
    assert recorded["observations"]


def test_disputed_grade_cannot_supply_gain(inputs):
    change = {
        "labels": [
            {"query": "q", "district": "north", "doc": "Z", "grade": 0},
            {"query": "q", "district": "north", "doc": "Z", "grade": 3},
        ]
    }
    inputs.update(change)
    data = execute(inputs)
    assert value_at(data, "gold.0.grades") == {}
    assert value_at(data, "disagreements.0.doc") == "Z"
    reviewed = inspect(inputs)
    assert reviewed["data"] == data
    assert reviewed["outputs"] == sorted(data)


def test_recorded_zero_is_a_valid_judgment(inputs):
    change = {"labels": [{"query": "q", "district": "north", "doc": "Z", "grade": 0}]}
    inputs.update(change)
    data = execute(inputs)
    assert value_at(data, "gold.0.grades.Z") == 0
    reviewed = inspect(inputs)
    assert reviewed["data"] == data
    assert reviewed["outputs"] == sorted(data)


def test_empty_annotations_do_not_invent_queries(inputs):
    change = {"labels": []}
    inputs.update(change)
    data = execute(inputs)
    assert value_at(data, "gold") == []
    assert value_at(data, "disagreements") == []
    reviewed = inspect(inputs)
    assert reviewed["data"] == data
    assert reviewed["outputs"] == sorted(data)


def test_missing_labels_is_a_contract_failure(inputs):
    inputs.pop("labels")
    with pytest.raises(StageInputError) as invalid:
        execute(inputs)
    assert invalid.value.stage == "judgment_book"
    assert invalid.value.fields == [{"field": "labels", "kind": "missing"}]
    assert "labels" in schema()["required"]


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
