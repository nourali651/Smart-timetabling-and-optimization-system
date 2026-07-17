from collections import defaultdict
from typing import Optional, Tuple
from .models import TimeSlot


class OccupancyMap:
    """
    Pure in-memory occupancy state.
    Prevents conflicts by tracking which resources are used at each TimeSlot.

    🔥 SOURCE OF TRUTH:
    - Lecture:
        - Group-based  → (group_id, course_id)
        - Track-based  → (track, course_id)
    - Section:
        - Subgroup
    """

    def __init__(self):
        # ======================
        # Staff / rooms
        # ======================
        self.doctors = defaultdict(set)      # doctor_id -> set[TimeSlot]
        self.assistants = defaultdict(set)   # assistant_id -> set[TimeSlot]
        self.rooms = defaultdict(set)        # room_id -> set[TimeSlot]

        # ======================
        # Lecture audience
        # ======================
        self.groups = defaultdict(set)   # group_id only
        self.tracks = defaultdict(set)  
        self.lecture_tracks = defaultdict(set)    # (track, course_id) -> set[TimeSlot]

        # ======================
        # Sections
        # ======================
        self.subgroups = defaultdict(set) 
          # subgroup_id -> set[TimeSlot]

    # ======================
    # CHECKS
    # ======================

    def is_doctor_free(self, doctor_id: int, slot: TimeSlot) -> bool:
        return slot not in self.doctors[doctor_id]

    def is_assistant_free(self, assistant_id: int, slot: TimeSlot) -> bool:
        return slot not in self.assistants[assistant_id]

    def is_room_free(self, room_id: int, slot: TimeSlot) -> bool:
        return slot not in self.rooms[room_id]

    # 🔹 Group-based lecture
    def is_group_free(self, group_id: int, slot: TimeSlot) -> bool:
        return slot not in self.groups[group_id]


    # 🔹 Track-based lecture
    def is_track_free(self, track: str, slot: TimeSlot) -> bool:
        return slot not in self.tracks[track]


    # 🔹 Section
    def is_subgroup_free(self, subgroup_id: int, slot: TimeSlot) -> bool:
        return slot not in self.subgroups[subgroup_id]
    


    # هل في Lecture لجروب معين (أي course)
    def is_group_busy(self, group_id: int, slot: TimeSlot) -> bool:
        for (g_id, _), slots in self.groups.items():
            if g_id == group_id and slot in slots:
                return True
        return False
    


# هل في Lecture لتراك معين (أي course)
    def is_track_busy(self, track: str, slot: TimeSlot) -> bool:
        for (t, _), slots in self.tracks.items():
            if t == track and slot in slots:
               return True
        return False


    # ======================
    # RESERVE (LOW LEVEL)
    # ======================

    def reserve_doctor(self, doctor_id: int, slot: TimeSlot) -> None:
        self.doctors[doctor_id].add(slot)

    def reserve_assistant(self, assistant_id: int, slot: TimeSlot) -> None:
        self.assistants[assistant_id].add(slot)

    def reserve_room(self, room_id: int, slot: TimeSlot) -> None:
        self.rooms[room_id].add(slot)

    def reserve_group(self, group_id: int, slot: TimeSlot) -> None:
        self.groups[group_id].add(slot)


    def reserve_track(self, track: str, slot: TimeSlot) -> None:
        self.tracks[track].add(slot)


    def reserve_subgroup(self, subgroup_id: int, slot: TimeSlot) -> None:
        self.subgroups[subgroup_id].add(slot)

    # ======================
    # BULK RESERVE (USED BY ALLOCATOR)
    # ======================

    def reserve_lecture(
        self,
        *,
        doctor_id: int,
        room_id: int,
        course_id: int,
        slot: TimeSlot,
        group_id: Optional[int] = None,
        track: Optional[str] = None,
    ) -> None:
        """
        Lecture MUST be either:
        - group-based  (group_id provided)
        - track-based  (track provided)
        """

        if (group_id is None and track is None) or (group_id is not None and track is not None):
            raise RuntimeError(
                "Lecture must have EXACTLY one of: group_id OR track"
            )

        self.reserve_doctor(doctor_id, slot)
        self.reserve_room(room_id, slot)

        if group_id is not None:
            self.reserve_group(group_id, slot)
        else:
            self.reserve_track(track, slot)
        if track:
            self.lecture_tracks[track].add(slot)




    def reserve_section(
    self,
    *,
    assistant_id: int,
    room_id: int,
    slot: TimeSlot,
    subgroup_id: int,
    track: str | None = None,
) -> None:
        self.reserve_assistant(assistant_id, slot)
        self.reserve_room(room_id, slot)
        self.reserve_subgroup(subgroup_id, slot)



    # ======================
    # DEBUG / STATS
    # ======================

    def stats(self) -> dict:
        return {
            "doctors": sum(len(v) for v in self.doctors.values()),
            "assistants": sum(len(v) for v in self.assistants.values()),
            "rooms": sum(len(v) for v in self.rooms.values()),
            "groups": sum(len(v) for v in self.groups.values()),
            "tracks": sum(len(v) for v in self.tracks.values()),
            "subgroups": sum(len(v) for v in self.subgroups.values()),
        }
