"""Read environment metadata without enabling network access."""
import os
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Settings:
    wordpress_base_url: str = ""
    wordpress_read_token: str = field(default="", repr=False)
    wordpress_application_username: str = field(default="", repr=False)
    wordpress_application_password: str = field(default="", repr=False)
    ga4_property_id: str = ""
    google_application_credentials: str = field(default="", repr=False)
    meta_ad_account_id: str = ""
    meta_access_token: str = field(default="", repr=False)
    report_timezone: str = "Asia/Shanghai"

    @classmethod
    def from_env(cls):
        return cls(**{name: os.environ.get(name.upper(), f.default)
                      for name, f in cls.__dataclass_fields__.items()})
