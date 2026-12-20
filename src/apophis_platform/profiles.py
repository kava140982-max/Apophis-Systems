from __future__ import annotations

import json
from pathlib import Path
from typing import Any


class ProfileError(ValueError):
    pass


def load_profiles(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("schema") != "apophis-european-platform/profiles-v1":
        raise ProfileError("unsupported profiles schema")
    profiles = data.get("profiles")
    if not isinstance(profiles, list) or not profiles:
        raise ProfileError("profiles must be a non-empty array")
    ids = [p.get("id") for p in profiles]
    if any(not isinstance(i, str) or not i for i in ids) or len(ids) != len(set(ids)):
        raise ProfileError("profile IDs must be non-empty and unique")
    for profile in profiles:
        for key in ("name", "purpose", "components", "capabilities", "activation", "network", "external_actions", "maturity"):
            if key not in profile:
                raise ProfileError(f"{profile.get('id')}: missing {key}")
        if profile["external_actions"] != "disabled":
            raise ProfileError(f"{profile['id']}: this build prohibits external actions")
    return data


def get_profile(data: dict[str, Any], profile_id: str) -> dict[str, Any]:
    for profile in data["profiles"]:
        if profile["id"] == profile_id:
            return profile
    raise ProfileError(f"unknown profile: {profile_id}")
