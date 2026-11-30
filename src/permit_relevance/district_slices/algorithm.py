from .contracts import DistrictSlices
from collections import defaultdict
from statistics import mean


def calculate(request: DistrictSlices) -> dict:
    metrics = request.metrics
    floor = request.floor
    min_queries = request.min_queries
    collected = defaultdict(list)
    for row in metrics:
        collected[row["district"]].append(row)
    districts = []
    for name, rows in sorted(collected.items()):
        measured = [
            row["ndcg"] for row in rows if row["ndcg"] is not None and row["submitted"]
        ]
        average = mean(measured) if measured else None
        status = (
            "needs-labels"
            if len(measured) < min_queries or any(not row["submitted"] for row in rows)
            else "below-floor"
            if average < floor
            else "pass"
        )
        districts.append(
            {
                "district": name,
                "scored": len(measured),
                "queries": len(rows),
                "ndcg": average,
                "status": status,
            }
        )
    return {"districts": districts}


def make_district_slices_receipt(request: DistrictSlices, output: dict) -> dict:
    if not (sum(x["queries"] for x in output["districts"]) == len(request.metrics)):
        raise ValueError("district_slices 结果无法与业务输入对账")
    return {
        "district_count": len(output["districts"]),
        "required_slice_quality": request.floor,
        "insufficient_slice_support": [
            r["district"] for r in output["districts"] if r["status"] == "needs-labels"
        ],
        "slice_support_required": request.min_queries,
        "failed_quality_gate": [
            r["district"] for r in output["districts"] if r["status"] == "below-floor"
        ],
        "lowest_measured_slice": min(
            (r["ndcg"] for r in output["districts"] if r["ndcg"] is not None),
            default=None,
        ),
        "district_searches_available": sum(r["scored"] for r in output["districts"]),
    }
