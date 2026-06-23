from __future__ import annotations
import os
from typing import Optional, Dict, Any, List
import httpx
from pydantic import TypeAdapter
from .models import VisitorGroup, GroupListResponse, SingleGroupResponse, ApiResponse


DEFAULT_BASE_URL = os.getenv("KDIXYNC_API_BASE", "https://kdixync-dev.workers.dev/api/v1")
DEFAULT_API_KEY = os.getenv("KDIXYNC_API_KEY", "")


class KdiXyncApiClient:
    def __init__(self, base_url: str = DEFAULT_BASE_URL, api_key: str = DEFAULT_API_KEY, timeout: float = 3.0):
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.timeout = timeout
        self._client = httpx.Client(base_url=self.base_url, timeout=self.timeout, headers=self._headers())

    def _headers(self) -> Dict[str, str]:
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["X-API-Key"] = self.api_key
        return headers

    def close(self):
        self._client.close()

    # Groups
    def list_groups(self, page: int = 1, limit: int = 20, status: Optional[str] = None, search: Optional[str] = None) -> GroupListResponse:
        params: Dict[str, Any] = {"page": page, "limit": limit}
        if status:
            params["status"] = status
        if search:
            params["search"] = search
        res = self._client.get("/groups", params=params)
        res.raise_for_status()
        data = res.json()
        return TypeAdapter(GroupListResponse).validate_python(data)

    def get_group(self, group_id: str) -> SingleGroupResponse:
        res = self._client.get(f"/groups/{group_id}")
        res.raise_for_status()
        data = res.json()
        return TypeAdapter(SingleGroupResponse).validate_python(data)

    def update_group(self, group_id: str, payload: Dict[str, Any]) -> SingleGroupResponse:
        res = self._client.put(f"/groups/{group_id}", json=payload)
        res.raise_for_status()
        data = res.json()
        return TypeAdapter(SingleGroupResponse).validate_python(data)

    def assign_card(self, group_id: str, nfc_card_idm: str) -> SingleGroupResponse:
        res = self._client.post(f"/groups/{group_id}/assign-card", json={"nfc_card_idm": nfc_card_idm})
        res.raise_for_status()
        data = res.json()
        return TypeAdapter(SingleGroupResponse).validate_python(data)

    def find_by_nfc(self, nfc_card_idm: str) -> SingleGroupResponse:
        res = self._client.get(f"/groups/nfc/{nfc_card_idm}")
        res.raise_for_status()
        data = res.json()
        return TypeAdapter(SingleGroupResponse).validate_python(data)

    def skip_group(self, group_id: str) -> SingleGroupResponse:
        res = self._client.post(f"/groups/{group_id}/skip")
        res.raise_for_status()
        data = res.json()
        return TypeAdapter(SingleGroupResponse).validate_python(data)

    def restore_group(self, group_id: str) -> SingleGroupResponse:
        res = self._client.post(f"/groups/{group_id}/restore")
        res.raise_for_status()
        data = res.json()
        return TypeAdapter(SingleGroupResponse).validate_python(data)

    def enter_venue(self, group_id: str) -> ApiResponse:
        res = self._client.post("/venue/enter", json={"group_id": group_id})
        res.raise_for_status()
        data = res.json()
        return TypeAdapter(ApiResponse).validate_python(data)

    def call_next(self) -> SingleGroupResponse:
        res = self._client.put("queue/call-next")
        res.raise_for_status()
        data = res.json()
        return TypeAdapter(SingleGroupResponse).validate_python(data)
        if res.status_code == 400:
            error_data = res.json()
            print(f"Error code: {error_data.get('error', {}).get('code')}")
            print(f"Error message: {error_data.get('error', {}).get('message')}")