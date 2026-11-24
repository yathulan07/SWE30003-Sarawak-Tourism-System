"""Staff identity without password hashes or session secrets."""
from dataclasses import dataclass

from ..constants import ROLES


@dataclass(frozen=True)
class StaffAccount:
    staff_id: int
    username: str
    full_name: str
    role: str  # canonical database value
    is_active: bool = True

    @property
    def name(self):
        return self.full_name

    @property
    def is_admin(self):
        return self.role == "Administrator"

    @property
    def role_label(self):
        return ROLES["administrator" if self.is_admin else "management_user"]

    @classmethod
    def from_row(cls, row):
        return cls(row["staff_id"], row["username"], row["full_name"],
                   row["role"], bool(row["is_active"]))
