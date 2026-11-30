from collections.abc import Mapping
from typing import Self

from pydantic import (
    BaseModel,
    ConfigDict,
    JsonValue,
    StrictInt,
    StrictStr,
    ValidationError,
    model_validator,
)


from typing_extensions import NotRequired, TypedDict


POLICY = "保留去重后的前 K 名，区分没有提交排序和提交空结果。"
STAGE = "ranked_permits"


class RankingsValueItem(TypedDict):
    docs: list[JsonValue]
    query: StrictStr


class GoldValueItemGrades(TypedDict):
    A: NotRequired[JsonValue]
    B: NotRequired[JsonValue]
    C: NotRequired[JsonValue]


class GoldValueItem(TypedDict):
    district: StrictStr
    grades: GoldValueItemGrades
    query: StrictStr


class RankedPermits(BaseModel):
    model_config = ConfigDict(extra="ignore", strict=True, allow_inf_nan=False)

    rankings: list[RankingsValueItem]
    gold: list[GoldValueItem]
    depth: StrictInt

    @model_validator(mode="after")
    def check_document(self) -> Self:
        if not (
            1 <= self.depth <= 40
            and len({r["query"] for r in self.rankings}) == len(self.rankings)
        ):
            raise ValueError("排序深度须在范围内，查询不能重复提交")
        if not (
            all(
                x["query"].strip() and all(doc.strip() for doc in x["docs"])
                for x in self.rankings
            )
        ):
            raise ValueError("搜索页提交中查询词及许可编号不能为空")
        if not (len({p["query"] for p in self.gold}) == len(self.gold)):
            raise ValueError("各查询只可匹配一份金标")
        if not (all(r["district"].strip() for r in self.gold)):
            raise ValueError("对齐排序前须登记金标所属片区")
        return self


class StageInputError(ValueError):
    def __init__(self, fields: list[dict[str, str]]):
        super().__init__(STAGE + " 输入无效")
        self.stage, self.fields = STAGE, fields


def decode(values: Mapping) -> RankedPermits:
    try:
        return RankedPermits.model_validate(values)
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
    model = RankedPermits.model_json_schema()
    return dict(
        stage=STAGE,
        policy=POLICY,
        fields=model["properties"],
        required=model["required"],
        definitions=model.get("$defs", {}),
    )
