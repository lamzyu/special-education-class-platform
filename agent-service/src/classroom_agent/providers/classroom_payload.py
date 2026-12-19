"""Remove independent communication-board content from classroom agent payloads."""

import re

_BOARD_CONTENT = re.compile(
    r"(?i)(?<![a-z])aac(?![a-z])|arasaac|(?<![a-z])pecs(?![a-z])|communication_board|辅助与替代沟通|图片交换沟通|辅助沟通|沟通板|沟通卡|交流板"
)
_CLAUSES = re.compile(r"[^，,、。！？；;\n]*[，,、。！？；;]?|\n")
_IDENTIFIERS = {"id", "type", "domain", "stage", "operation", "status", "role", "audience",
                "protocol_version", "contract_version", "source_kind", "review_status",
                "practice_format", "recording_unit", "snapshot_origin", "action"}


def _mentions_board(value):
    return isinstance(value, str) and bool(_BOARD_CONTENT.search(value))


def classroom_payload(payload):
    """Return a copy suited to classroom agents, leaving persisted teacher data alone."""
    removed_supports = set()
    removed_materials = set()
    removed_assets = set()

    def collect(value):
        if isinstance(value, list):
            for item in value:
                collect(item)
        elif isinstance(value, dict):
            if value.get("type") == "communication_board" and value.get("id"):
                removed_supports.add(value["id"])
            name = value.get("name", "")
            alt = value.get("alt", "")
            if _mentions_board(name) or _mentions_board(alt):
                if value.get("id"):
                    removed_materials.add(value["id"])
                if value.get("asset_id"):
                    removed_assets.add(value["asset_id"])
            for item in value.values():
                collect(item)

    def clean(value, key=""):
        if isinstance(value, list):
            if key in {"communication_modes", "accepted_response_modes"}:
                return [item for item in value if item != "aac"]
            if key == "routine_support_ids":
                return [item for item in value if item not in removed_supports]
            if key == "material_ids":
                return [item for item in value if item not in removed_materials]
            result = []
            for item in value:
                if isinstance(item, dict):
                    if item.get("type") == "communication_board":
                        continue
                    if item.get("id") in removed_materials or item.get("asset_id") in removed_assets:
                        continue
                    if key in {"resources", "available_assets", "references"} and any(
                        _mentions_board(item.get(field)) for field in ("title", "name", "alt", "knowledge_id")
                    ):
                        continue
                cleaned = clean(item, key)
                if cleaned == "" and isinstance(item, str) and _mentions_board(item):
                    continue
                if key == "blocks" and isinstance(item, dict) and item.get("type") == "text":
                    if _mentions_board(item.get("text")) and not cleaned.get("text", "").strip():
                        continue
                if key == "resources" and isinstance(item, dict) and item.get("blocks"):
                    if not cleaned.get("blocks"):
                        continue
                result.append(cleaned)
            return result
        if isinstance(value, dict):
            return {name: clean(item, name) for name, item in value.items()}
        if not isinstance(value, str) or key in _IDENTIFIERS or key.endswith("_id") or key.endswith("_ids"):
            return value
        if not _mentions_board(value):
            return value
        return "".join(part for part in _CLAUSES.findall(value) if not _mentions_board(part)).strip().strip("，,、；;")

    collect(payload)
    return clean(payload)
