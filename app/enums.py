from enum import Enum


class Role(str, Enum):
    ADMIN = "ADMIN"
    USER = "USER"


class EnrichmentStatus(str, Enum):
    PENDING = "PENDING"
    COMPLETED = "COMPLETED"
    NOT_FOUND = "NOT_FOUND"
    FAILED = "FAILED"
