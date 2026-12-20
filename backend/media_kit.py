"""Private, user-editable media kit. No external AI or provider calls."""
from typing import Literal
from urllib.parse import urlsplit
from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator, model_validator


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class ManualMetric(StrictModel):
    platform: Literal["instagram", "youtube", "facebook", "other"]
    name: str = Field(default="", max_length=100)
    audience: int | None = Field(default=None, ge=0, le=10_000_000_000)
    views: int | None = Field(default=None, ge=0, le=10_000_000_000)
    views_period: Literal["last_28_days", "last_30_days", "lifetime", "average_per_post"] = "last_30_days"


class Offering(StrictModel):
    service: str = Field(min_length=1, max_length=100)
    rate: str = Field(default="", max_length=80)


class MediaKitInput(StrictModel):
    display_name: str = Field(min_length=1, max_length=100)
    bio: str = Field(default="", max_length=900)
    niche: str = Field(default="", max_length=100)
    location: str = Field(default="", max_length=200)
    language: str = Field(default="", max_length=100)
    contact_email: EmailStr | Literal[""] = ""
    theme: Literal["classic", "editorial", "minimal"] = "classic"
    social_links: list[str] = Field(default_factory=list, max_length=10)
    selected_account_ids: list[int] = Field(default_factory=list, max_length=10)
    manual_metrics: list[ManualMetric] = Field(default_factory=list, max_length=5)
    offerings: list[Offering] = Field(default_factory=list, max_length=6)

    @field_validator("social_links")
    @classmethod
    def valid_links(cls, links):
        result = []
        for link in links:
            link = link.strip()
            try:
                url = urlsplit(link)
                if (len(link) > 500 or url.scheme != "https" or not url.hostname
                    or url.username or url.password or any(c.isspace() for c in link)):
                    raise ValueError()
            except ValueError:
                raise ValueError("Use a valid HTTPS social or portfolio link") from None
            if link not in result:
                result.append(link)
        return result

    @field_validator("selected_account_ids")
    @classmethod
    def valid_ids(cls, values):
        if any(x <= 0 for x in values):
            raise ValueError("Invalid social account")
        return list(dict.fromkeys(values))
