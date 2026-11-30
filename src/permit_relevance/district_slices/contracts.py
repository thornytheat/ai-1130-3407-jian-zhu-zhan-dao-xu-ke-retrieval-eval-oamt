from collections.abc import Mapping
from typing import Self

from pydantic import (
    BaseModel,
    ConfigDict,
    StrictBool,
    StrictInt,
    StrictStr,
    ValidationError,
    model_validator,
)


from typing_extensions import TypedDict


POLICY = "按施工片区独立聚合有分查询，小样本或缺交排序需要补评。"
STAGE = "district_slices"


class MetricsValueItem(TypedDict):
    district: StrictStr
    ndcg: float
    query: StrictStr
    submitted: StrictBool
    unknown: StrictInt


class DistrictSlices(BaseModel):
    model_config = ConfigDict(extra="ignore", strict=True, allow_inf_nan=False)

    metrics: list[MetricsValueItem]
    floor: float
    min_queries: StrictInt

    @model_validator(mode="after")
    def check_document(self) -> Self:
        if not (0 <= self.floor <= 1 and self.min_queries >= 1):
            raise ValueError("判定下限须为概率且片区样本数为正")
        if not (all(r["ndcg"] is None or 0 <= r["ndcg"] <= 1 for r in self.metrics)):
            raise ValueError("归一检索增益应落在零至一")
        if not (len({m["query"] for m in self.metrics}) == len(self.metrics)):
            raise ValueError("每条搜索式只贡献一个分片成绩")
        if not (all(sample["unknown"] >= 0 for sample in self.metrics)):
            raise ValueError("未标注检索结果数不得为负")
        return self


class StageInputError(ValueError):
    def __init__(self, fields: list[dict[str, str]]):
        super().__init__(STAGE + " 输入无效")
        self.stage, self.fields = STAGE, fields


def decode(values: Mapping) -> DistrictSlices:
    try:
        return DistrictSlices.model_validate(values)
    except ValidationError as error:
        issues = [
            dict(
                field=".".join(map(str, item["loc"])) or "business_data",
                kind=item["type"],
            )
            for item in error.errors(
                include_input=False, include_context=False, include_url=False
            )
        ]
        for item, issue in zip(error.errors(include_input=False), issues, strict=True):
            if not item["loc"]:
                issue["detail"] = item["msg"]
        raise StageInputError(issues) from error


def inventory() -> dict:
    model = DistrictSlices.model_json_schema()
    return dict(
        stage=STAGE,
        policy=POLICY,
        fields=model["properties"],
        required=model["required"],
        definitions=model.get("$defs", {}),
    )
