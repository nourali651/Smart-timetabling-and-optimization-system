from typing import Optional, List


def normalize_string(value: Optional[str]) -> Optional[str]:
    if value is None:
        return None

    value = str(value).strip()   # 🔥 ensure string + strip

    if not value:
        return None

    if value.lower() == "null":
        return None

    return value.lower()


def normalize_groups(groups_raw: Optional[str]) -> List[str]:
    if not groups_raw:
        return []

    groups_raw = str(groups_raw).strip()   # 🔥 ensure string
    if not groups_raw or groups_raw.lower() == "null":
        return []

    groups_raw = groups_raw.replace(" ", "")
    groups_raw = groups_raw.replace("/", ",")

    parts = groups_raw.split(",")
    return [p.lower() for p in parts if p]


def normalize_tracks(tracks_raw: Optional[str]) -> List[str]:
    if not tracks_raw:
        return []

    tracks_raw = str(tracks_raw).strip()   # 🔥 ensure string
    if not tracks_raw or tracks_raw.lower() == "null":
        return []

    tracks_raw = tracks_raw.replace(" ", "")
    tracks_raw = tracks_raw.replace("/", ",")

    parts = tracks_raw.split(",")
    return [p.lower() for p in parts if p]
