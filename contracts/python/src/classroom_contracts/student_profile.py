from datetime import date
from typing import Annotated

from pydantic import AwareDatetime, Field

from .enums import GrowthEntryKind
from .models import DTO, Id, InputDTO


class AbcRecordInput(InputDTO):
    title: str = ""
    observed_at: AwareDatetime
    antecedent: str
    behavior: str
    consequence: str
    note: str = ""

class AbcRecord(DTO):
    id: Id
    title: str = ""
    observed_at: AwareDatetime
    antecedent: str
    behavior: str
    consequence: str
    note: str

class GrowthEntryInput(InputDTO):
    kind: GrowthEntryKind
    occurred_at: date
    title: Annotated[str, Field(min_length=1, max_length=200)]
    description: str = ""
    asset_id: Id | None = None

class GrowthEntry(DTO):
    id: Id
    kind: GrowthEntryKind
    occurred_at: date
    title: str
    description: str
    asset_id: Id | None
    created_at: AwareDatetime
