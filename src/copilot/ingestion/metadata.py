from datetime import date
from enum import Enum

from pydantic import BaseModel


class DocType(str, Enum):
    faq = "faq"
    troubleshooting = "troubleshooting"
    onboarding = "onboarding"
    api_docs = "api_docs"
    release_notes = "release_notes"
    policy = "policy"


class AccessLevel(str, Enum):
    public = "public"
    internal = "internal"


class DocMetadata(BaseModel):
    doc_id: str
    source_name: str
    doc_type: DocType
    section: str
    last_updated: date
    access_level: AccessLevel = AccessLevel.public
