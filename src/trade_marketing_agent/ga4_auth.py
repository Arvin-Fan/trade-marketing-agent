"""Only explicit local credential files, selected by environment variables."""
import json
import os
from pathlib import Path

from .ga4_plan import READONLY_SCOPE


class CredentialUnavailable(RuntimeError):
    pass

def external_file(variable):
    value = os.environ.get(variable)
    if not value:
        raise CredentialUnavailable("credential_path_not_configured")
    path = Path(value).expanduser().resolve()
    workspace = Path(__file__).resolve().parents[2]
    if path.is_relative_to(workspace):
        raise CredentialUnavailable("credentials_must_be_outside_repository")
    if not path.is_file():
        raise CredentialUnavailable("credential_file_missing")
    return path

def load_credentials():
    # No ADC auto-discovery, external-account executable configs or interactive auth.
    variable = "GOOGLE_OAUTH_TOKEN_FILE" if os.environ.get("GOOGLE_OAUTH_TOKEN_FILE") else "GOOGLE_APPLICATION_CREDENTIALS"
    path = external_file(variable)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if data.get("token_uri", "https://oauth2.googleapis.com/token") != "https://oauth2.googleapis.com/token":
            raise CredentialUnavailable("unapproved_token_endpoint")
        if variable == "GOOGLE_OAUTH_TOKEN_FILE":
            if data.get("type") != "authorized_user" or set(data.get("scopes", [])) != {READONLY_SCOPE}:
                raise CredentialUnavailable("oauth_scope_or_type_rejected")
            from google.oauth2.credentials import Credentials
            return Credentials.from_authorized_user_info(data, scopes=[READONLY_SCOPE])
        if data.get("type") != "service_account":
            raise CredentialUnavailable("service_identity_type_not_supported")
        from google.oauth2 import service_account
        return service_account.Credentials.from_service_account_info(data, scopes=[READONLY_SCOPE])
    except CredentialUnavailable:
        raise
    except Exception:  # noqa: BLE001 - suppress provider-specific credential details
        raise CredentialUnavailable("credential_load_failed_no_secret_details_logged") from None
