from collections.abc import Mapping
from typing import Self

from pydantic import (
    BaseModel,
    ConfigDict,
    JsonValue,
    StrictBool,
    StrictInt,
    StrictStr,
    ValidationError,
    model_validator,
)


from typing_extensions import NotRequired, TypedDict


POLICY = "按等级计算折损累计增益。无正等级的查询单列，不将缺判误作满分。"
STAGE = "graded_gain"


class AlignedValueItemGrades(TypedDict):
    A: NotRequired[JsonValue]
    B: NotRequired[JsonValue]
    C: NotRequired[JsonValue]
    X: NotRequired[JsonValue]


class AlignedValueItem(TypedDict):
    district: StrictStr
    docs: list[JsonValue]
    grades: AlignedValueItemGrades
    query: StrictStr
    submitted: StrictBool


class GradedGain(BaseModel):
    model_config = ConfigDict(extra="ignore", strict=True, allow_inf_nan=False)

    aligned: list[AlignedValueItem]
    depth: StrictInt

    @model_validator(mode="after")
    def check_document(self) -> Self:
        if not (self.depth >= 1):
            raise ValueError("计算深度必须大于零")
        if not (all(len(row["docs"]) == len(set(row["docs"])) for row in self.aligned)):
            raise ValueError("计算增益的许可文档须预先去重")
        if not (
            all(
                all(0 <= grade <= 3 for grade in row["grades"].values())
                for row in self.aligned
            )
        ):
            raise ValueError("增益输入定级不得超过三分")
        if not (len({e["query"] for e in self.aligned}) == len(self.aligned)):
            raise ValueError("对齐的排序记录须一查询一行")
        return self


class StageInputError(ValueError):
    def __init__(self, fields: list[dict[str, str]]):
        super().__init__(STAGE + " 输入无效")
        self.stage, self.fields = STAGE, fields


def decode(values: Mapping) -> GradedGain:
    try:
        return GradedGain.model_validate(values)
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
    model = GradedGain.model_json_schema()
    return dict(
        stage=STAGE,
        policy=POLICY,
        fields=model["properties"],
        required=model["required"],
        definitions=model.get("$defs", {}),
    )
