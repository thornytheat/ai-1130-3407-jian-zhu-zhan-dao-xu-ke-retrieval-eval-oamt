from .contracts import JudgmentBook
from collections import defaultdict


def calculate(request: JudgmentBook) -> dict:
    labels = request.labels
    by_query = defaultdict(lambda: defaultdict(set))
    regions = defaultdict(set)
    for label in labels:
        key = label["query"]
        regions[key].add(label["district"])
        by_query[key][label["doc"]].add(label["grade"])
    gold, disputes = [], []
    for query, rows in sorted(by_query.items()):
        if len(regions[query]) != 1:
            raise ValueError("同一查询无法归入唯一施工片区")
        good = {}
        for doc, grades in sorted(rows.items()):
            if len(grades) == 1:
                good[doc] = next(iter(grades))
            else:
                disputes.append({"query": query, "doc": doc})
        gold.append(
            {"query": query, "district": next(iter(regions[query])), "grades": good}
        )
    return {"gold": gold, "disagreements": disputes}


def make_judgment_book_receipt(request: JudgmentBook, output: dict) -> dict:
    if not (
        sum(len(row["grades"]) for row in output["gold"]) + len(output["disagreements"])
        <= len(request.labels)
    ):
        raise ValueError("judgment_book 结果无法与业务输入对账")
    return {
        "labeled_queries": len(output["gold"]),
        "nonzero_judgments": sum(
            sum(g > 0 for g in r["grades"].values()) for r in output["gold"]
        ),
        "disputed_permit_ids": [r["doc"] for r in output["disagreements"]],
        "annotated_districts": sorted({r["district"] for r in output["gold"]}),
        "active_judgments_by_query": {
            r["query"]: len(r["grades"]) for r in output["gold"]
        },
        "registered_grades": sorted({r["grade"] for r in request.labels}),
        "raw_assessments": len(request.labels),
    }
