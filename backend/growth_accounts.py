"""Free creator referral credits and brand account validation."""
from typing import Literal
from urllib.parse import urlsplit
from pydantic import Field, field_validator
from media_kit import StrictModel

REFERRAL_REWARD = 2
REFERRAL_CAP = 5


def profile_complete(profile):
    return bool(profile and all(str(profile.get(k) or "").strip() for k in ("name","city","country","niche"))
                and profile.get("social_links"))


class BrandProfileInput(StrictModel):
    company_name: str = Field(min_length=2,max_length=150)
    contact_name: str = Field(min_length=2,max_length=100)
    website: str = Field(min_length=8,max_length=500)
    city: str = Field(min_length=1,max_length=100)
    country: str = Field(min_length=1,max_length=100)
    niche: str = Field(min_length=1,max_length=100)
    description: str = Field(default="",max_length=1000)

    @field_validator("website")
    @classmethod
    def safe_url(cls,value):
        try:
            url=urlsplit(value)
            if (url.scheme!="https" or not url.hostname or url.username or url.password
                or any(c.isspace() for c in value)):
                raise ValueError()
        except ValueError:
            raise ValueError("Enter a valid HTTPS business website") from None
        return value


class BrandReviewInput(StrictModel):
    decision: Literal["approved","rejected"]
    note: str = Field(default="",max_length=500)
