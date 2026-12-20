"""Explicit opt-in publishing of creator-provided media kit details.

Provider OAuth tokens, private profile data and connected social snapshots are never
part of the public payload. Publishing creates an allowlisted snapshot of the draft.
"""
from pydantic import Field, field_validator
from media_kit import StrictModel, MediaKitInput

RESERVED = {"admin", "api", "login", "register", "support", "help", "new", "null",
            "undefined", "collabscout", "privacy", "terms", "me", "creator", "creators"}


class PortfolioPublish(StrictModel):
    slug: str = Field(min_length=3, max_length=50, pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
    include_contact: bool = False
    include_location: bool = False
    include_metrics: bool = False
    include_rates: bool = False
    confirm_public: bool = False

    @field_validator("slug")
    @classmethod
    def not_reserved(cls, value):
        if value in RESERVED:
            raise ValueError("Choose another portfolio URL")
        return value


def public_snapshot(draft: dict, options: PortfolioPublish) -> dict:
    # Validate existing drafts and construct a new allowlisted payload. Never copy
    # arbitrary JSON keys or private account fields into the public response.
    kit = MediaKitInput.model_validate(draft)
    return {
        "display_name": kit.display_name,
        "bio": kit.bio,
        "niche": kit.niche,
        "language": kit.language,
        "location": kit.location if options.include_location else "",
        "contact_email": str(kit.contact_email) if options.include_contact else "",
        "theme": kit.theme,
        "social_links": list(kit.social_links),
        "manual_metrics": [
            metric.model_dump(mode="json") for metric in kit.manual_metrics
        ] if options.include_metrics else [],
        "offerings": [
            {"service": o.service, "rate": o.rate if options.include_rates else ""}
            for o in kit.offerings
        ],
    }
