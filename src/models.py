from __future__ import annotations
from typing import Optional, List, Dict, Any, Literal
from pydantic import BaseModel


GroupStatus = Literal[
    "registered", "waiting", "called", "entered", "completed", "skipped", "canceled"
]


class VisitorGroup(BaseModel):
    group_id: str
    nfc_card_idm: Optional[str] = None
    group_name: str
    member_count: int
    queue_number: int
    status: GroupStatus
    codehunter_played: bool
    bugsweeper_played: bool
    classroomfinder_played: bool
    datahunting_played: bool
    nazotokirush_played: bool
    registered_at: str
    updated_at: str


class Pagination(BaseModel):
    page: int
    limit: int
    total: int
    totalPages: int


class ApiResponse(BaseModel):
    success: bool
    data: Any | None = None
    pagination: Optional[Pagination] = None


class GroupListResponse(ApiResponse):
    data: List[VisitorGroup]


class SingleGroupResponse(ApiResponse):
    data: VisitorGroup
