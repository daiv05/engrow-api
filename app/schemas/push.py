from urllib.parse import urlsplit

from pydantic import BaseModel, Field, field_validator

PUSH_SERVICE_HOST_SUFFIXES = (
    ".googleapis.com",
    ".push.services.mozilla.com",
    ".push.apple.com",
    ".notify.windows.com",
)


class PushSubscriptionKeys(BaseModel):
    p256dh: str = Field(max_length=256)
    auth: str = Field(max_length=256)


def validate_push_endpoint(endpoint: str) -> str:
    """Accept only https endpoints hosted by the known browser push services."""
    parts = urlsplit(endpoint)
    host = (parts.hostname or "").lower()
    if (
        len(endpoint) > 2048
        or parts.scheme != "https"
        or parts.username is not None
        or parts.password is not None
        or parts.port not in (None, 443)
        or not host.endswith(PUSH_SERVICE_HOST_SUFFIXES)
    ):
        raise ValueError("Unsupported push endpoint")
    return endpoint


class PushSubscriptionCreate(BaseModel):
    endpoint: str
    keys: PushSubscriptionKeys

    _check_endpoint = field_validator("endpoint")(validate_push_endpoint)


class PushUnsubscribeRequest(BaseModel):
    endpoint: str = Field(max_length=2048)
