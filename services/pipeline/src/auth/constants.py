from enum import StrEnum


class Role(StrEnum):
    ADMIN = "ADMIN"
    CASE_MANAGER = "CASE_MANAGER"
    COUNSEL = "COUNSEL"
    REVIEWER = "REVIEWER"
    VIEWER = "VIEWER"
    SYSTEM = "SYSTEM"  # service-to-service tokens only; never stored in app.roles
