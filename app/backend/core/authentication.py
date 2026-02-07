# Refactored from https://github.com/Azure-Samples/ms-identity-python-on-behalf-of

import base64
import json
import logging
import re
from typing import Any, Optional

import aiohttp
import jwt
from azure.search.documents.aio import SearchClient
from azure.search.documents.indexes.models import SearchIndex
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from msal import ConfidentialClientApplication
from msal.token_cache import TokenCache
from tenacity import (
    AsyncRetrying,
    retry_if_exception_type,
    stop_after_attempt,
    wait_random_exponential,
)


# AuthError is raised when the authentication token sent by the client UI cannot be parsed or there is an authentication error accessing the graph API
class AuthError(Exception):
    def __init__(self, error, status_code):
        self.error = error
        self.status_code = status_code

    def __str__(self) -> str:
        return self.error or ""


class AuthenticationHelper:
    scope: str = "https://search.azure.com/.default"

    # Google OIDC endpoints for direct Google Sign-In
    GOOGLE_JWKS_URL = "https://www.googleapis.com/oauth2/v3/certs"
    GOOGLE_ISSUERS = ("accounts.google.com", "https://accounts.google.com")

    def __init__(
        self,
        search_index: Optional[SearchIndex],
        use_authentication: bool,
        server_app_id: Optional[str],
        server_app_secret: Optional[str],
        client_app_id: Optional[str],
        tenant_id: Optional[str],
        enforce_access_control: bool = False,
        enable_unauthenticated_access: bool = False,
        google_client_id: Optional[str] = None,
    ):
        self.use_authentication = use_authentication
        self.server_app_id = server_app_id
        self.server_app_secret = server_app_secret
        self.client_app_id = client_app_id
        self.tenant_id = tenant_id
        self.google_client_id = google_client_id
        # Use 'common' authority so both personal Microsoft accounts and work/school accounts can sign in.
        # A tenant-specific authority would block accounts not present in that tenant (AADSTS90072).
        self.authority = "https://login.microsoftonline.com/common"
        self.valid_audiences = [f"api://{server_app_id}", str(server_app_id)]
        # Regex patterns to accept issuers from any tenant (multi-tenant + personal accounts).
        # Personal accounts use tenant 9188040d-6c67-4c5b-b112-36a304b66dad.
        # Work/school accounts use their org tenant ID.
        self._issuer_patterns = [
            re.compile(r"^https://login\.microsoftonline\.com/[0-9a-f-]+/v2\.0$"),
            re.compile(r"^https://sts\.windows\.net/[0-9a-f-]+/$"),
        ]
        # See https://learn.microsoft.com/entra/identity-platform/access-tokens#validate-the-issuer for more information on token validation
        self.key_url = f"{self.authority}/discovery/v2.0/keys"

        if self.use_authentication:
            field_names = [field.name for field in search_index.fields] if search_index else []
            self.has_auth_fields = "oids" in field_names and "groups" in field_names
            self.enforce_access_control = enforce_access_control
            self.enable_unauthenticated_access = enable_unauthenticated_access
            # timeout=30 avoids hanging indefinitely if login.microsoftonline.com is unreachable (e.g. network/firewall)
            self.confidential_client = ConfidentialClientApplication(
                server_app_id,
                authority=self.authority,
                client_credential=server_app_secret,
                token_cache=TokenCache(),
                timeout=30,
            )
        else:
            self.has_auth_fields = False
            self.enforce_access_control = False
            self.enable_unauthenticated_access = True

    def get_auth_setup_for_client(self) -> dict[str, Any]:
        # returns MSAL.js settings used by the client app
        return {
            "useLogin": self.use_authentication,  # Whether or not login elements are enabled on the UI
            "requireAccessControl": self.enforce_access_control,  # Whether or not access control is required to access documents with access control lists
            "enableUnauthenticatedAccess": self.enable_unauthenticated_access,  # Whether or not the user can access the app without login
            "msalConfig": {
                "auth": {
                    "clientId": self.client_app_id,  # Client app id used for login
                    "authority": self.authority,  # Directory to use for login https://learn.microsoft.com/entra/identity-platform/msal-client-application-configuration#authority
                    "redirectUri": "/redirect",  # Points to window.location.origin. You must register this URI on Azure Portal/App Registration.
                    "postLogoutRedirectUri": "/login",  # Navigate to login screen after logout (SPA serves index.html at /login).
                    "navigateToLoginRequestUrl": False,  # If "true", will navigate back to the original request location before processing the auth code response.
                },
                "cache": {
                    # Configures cache location. "sessionStorage" is more secure, but "localStorage" gives you SSO between tabs.
                    "cacheLocation": "localStorage",
                    # Set this to "true" if you are having issues on IE11 or Edge
                    "storeAuthStateInCookie": False,
                },
            },
            "loginRequest": {
                # Include the API scope so the user consents during login.
                # MSAL.js automatically adds OIDC scopes (openid, profile, email) to login requests.
                # Without the API scope here, acquireTokenSilent() fails for the API scope later
                # because the user never consented to it, causing 403s on API calls.
                "scopes": [f"api://{self.server_app_id}/access_as_user"],
                # Uncomment the following line to cause a consent dialog to appear on every login
                # For more information, please visit https://learn.microsoft.com/entra/identity-platform/v2-oauth2-auth-code-flow#request-an-authorization-code
                # "prompt": "consent"
            },
            "tokenRequest": {
                "scopes": [f"api://{self.server_app_id}/access_as_user"],
            },
            # Google Client ID for direct Google Sign-In (bypasses Entra federation).
            # When set, the frontend renders a Google Sign-In button via Google Identity Services.
            "googleClientId": self.google_client_id or "",
        }

    @staticmethod
    def get_token_auth_header(headers: dict) -> str:
        # Obtains the Access Token from the Authorization Header
        auth = headers.get("Authorization")
        if auth:
            parts = auth.split()

            if parts[0].lower() != "bearer":
                raise AuthError(error="Authorization header must start with Bearer", status_code=401)
            elif len(parts) == 1:
                raise AuthError(error="Token not found", status_code=401)
            elif len(parts) > 2:
                raise AuthError(error="Authorization header must be Bearer token", status_code=401)

            token = parts[1]
            return token

        # App services built-in authentication passes the access token directly as a header
        # To learn more, please visit https://learn.microsoft.com/azure/app-service/configure-authentication-oauth-tokens
        token = headers.get("x-ms-token-aad-access-token")
        if token:
            return token

        raise AuthError(error="Authorization header is expected", status_code=401)

    @staticmethod
    def _extract_oid_from_token(token: str) -> Optional[str]:
        """Decode the token (without verification) to extract the 'oid' claim.
        Falls back to 'sub' if 'oid' is not present (personal accounts)."""
        try:
            claims = jwt.decode(token, options={"verify_signature": False})
            return claims.get("oid") or claims.get("sub")
        except Exception:
            return None

    async def get_auth_claims_if_enabled(self, headers: dict) -> dict[str, Any]:
        if not self.use_authentication:
            return {}
        try:
            # Read the authentication token from the authorization header
            auth_token = AuthenticationHelper.get_token_auth_header(headers)

            # Check if this is a Google ID token (direct Google Sign-In).
            # Google tokens are validated separately and don't use the OBO flow.
            if self._is_google_token(auth_token):
                google_claims = await self._validate_google_token(auth_token)
                logging.info("Google user authenticated: %s (sub=%s)", google_claims.get("email"), google_claims["oid"])
                return {"oid": google_claims["oid"]}

            # Entra token: validate and then try the on-behalf-of flow
            await self.validate_access_token(auth_token)

            # Try the on-behalf-of flow to acquire an Azure Search token.
            # This works for org accounts but fails for personal Microsoft accounts
            # (personal accounts can't get tokens for https://search.azure.com).
            # When OBO fails and access control is NOT enforced, fall back to extracting
            # the user OID directly from the validated token.
            search_resource_access_token = self.confidential_client.acquire_token_on_behalf_of(
                user_assertion=auth_token, scopes=[self.scope]
            )
            if "error" in search_resource_access_token:
                # OBO failed — this is expected for personal accounts (AADSTS70011 invalid_scope).
                # If access control is enforced, we need the OBO token and must fail.
                if self.enforce_access_control:
                    raise AuthError(error=str(search_resource_access_token), status_code=401)
                # Otherwise, extract OID from the validated token and continue without Search token.
                oid = self._extract_oid_from_token(auth_token)
                if oid:
                    logging.info("OBO flow failed (likely personal account); using OID from user token: %s", oid)
                    return {"oid": oid}
                raise AuthError(error="Could not extract user identifier from token", status_code=401)

            id_token_claims = search_resource_access_token["id_token_claims"]
            auth_claims = {"oid": id_token_claims["oid"]}
            # Only pass on the access token if access control is required
            # See https://learn.microsoft.com/azure/search/search-query-access-control-rbac-enforcement for more information
            if self.enforce_access_control:
                access_token = search_resource_access_token["access_token"]
                auth_claims["access_token"] = access_token
            return auth_claims
        except AuthError as e:
            logging.exception("Exception getting authorization information - " + json.dumps(e.error))
            if not self.enable_unauthenticated_access:
                raise
            return {}
        except Exception as e:
            # Log timeout/connection errors to login.microsoftonline.com with a clear hint
            if "Timeout" in type(e).__name__ or "Connection" in type(e).__name__ or "timed out" in str(e).lower():
                logging.error(
                    "Auth token exchange failed: cannot reach login.microsoftonline.com (timeout or connection error). "
                    "Check network, VPN, firewall, or proxy. Error: %s",
                    e,
                )
            else:
                logging.exception("Exception getting authorization information")
            if not self.enable_unauthenticated_access:
                raise
            return {}

    async def check_path_auth(self, path: str, auth_claims: dict[str, Any], search_client: SearchClient) -> bool:
        # If there was no access control or no path, then the path is allowed
        if not self.enforce_access_control or len(path) == 0:
            return True

        # Remove any fragment string from the path before checking
        fragment_index = path.find("#")
        if fragment_index != -1:
            path = path[:fragment_index]

        # Filter down to only chunks that are from the specific source file
        # Sourcepage is used for GPT-4V
        # Replace ' with '' to escape the single quote for the filter
        # https://learn.microsoft.com/azure/search/query-odata-filter-orderby-syntax#escaping-special-characters-in-string-constants
        path_for_filter = path.replace("'", "''")
        filter = f"(sourcefile eq '{path_for_filter}') or (sourcepage eq '{path_for_filter}')"

        # If the filter returns any results, the user is allowed to access the document
        # Otherwise, access is denied
        results = await search_client.search(
            search_text="*", top=1, filter=filter, x_ms_query_source_authorization=auth_claims["access_token"]
        )
        allowed = False
        async for _ in results:
            allowed = True
            break

        return allowed

    async def create_pem_format(self, jwks, token):
        unverified_header = jwt.get_unverified_header(token)
        for key in jwks["keys"]:
            if key["kid"] == unverified_header["kid"]:
                # Construct the RSA public key
                public_numbers = rsa.RSAPublicNumbers(
                    e=int.from_bytes(base64.urlsafe_b64decode(key["e"] + "=="), byteorder="big"),
                    n=int.from_bytes(base64.urlsafe_b64decode(key["n"] + "=="), byteorder="big"),
                )
                public_key = public_numbers.public_key()

                # Convert to PEM format
                pem_key = public_key.public_bytes(
                    encoding=serialization.Encoding.PEM, format=serialization.PublicFormat.SubjectPublicKeyInfo
                )
                rsa_key = pem_key
                return rsa_key

    def _is_google_token(self, token: str) -> bool:
        """Peek at the unverified token to check if it was issued by Google."""
        try:
            claims = jwt.decode(token, options={"verify_signature": False})
            return claims.get("iss") in self.GOOGLE_ISSUERS
        except Exception:
            return False

    async def _validate_google_token(self, token: str) -> dict[str, Any]:
        """Validate a Google ID token and return user claims."""
        if not self.google_client_id:
            raise AuthError("Google sign-in is not configured", 401)

        # Fetch Google's JWKS
        jwks = None
        async for attempt in AsyncRetrying(
            retry=retry_if_exception_type(AuthError),
            wait=wait_random_exponential(min=15, max=60),
            stop=stop_after_attempt(5),
        ):
            with attempt:
                async with aiohttp.ClientSession() as session:
                    async with session.get(url=self.GOOGLE_JWKS_URL) as resp:
                        if resp.status in [500, 502, 503, 504]:
                            raise AuthError(f"Failed to get Google keys: {await resp.text()}", resp.status)
                        jwks = await resp.json()

        if not jwks or "keys" not in jwks:
            raise AuthError("Unable to get Google keys to validate token.", 401)

        try:
            unverified_claims = jwt.decode(token, options={"verify_signature": False})
            issuer = unverified_claims.get("iss")
            rsa_key = await self.create_pem_format(jwks, token)
        except jwt.PyJWTError as exc:
            raise AuthError("Unable to parse Google token.", 401) from exc

        if not rsa_key:
            raise AuthError("Unable to find matching Google signing key", 401)

        if issuer not in self.GOOGLE_ISSUERS:
            raise AuthError(f"Google token issuer {issuer} is not trusted", 401)

        try:
            claims = jwt.decode(
                token, rsa_key, algorithms=["RS256"],
                audience=self.google_client_id, issuer=issuer,
            )
        except jwt.ExpiredSignatureError as exc:
            raise AuthError("Google token is expired", 401) from exc
        except (jwt.InvalidAudienceError, jwt.InvalidIssuerError) as exc:
            raise AuthError("Google token has incorrect audience or issuer", 401) from exc
        except Exception as exc:
            raise AuthError("Unable to validate Google token.", 401) from exc

        # Return standardized claims -- use Google 'sub' as 'oid' for Cosmos chat history
        return {
            "oid": claims["sub"],
            "email": claims.get("email"),
            "name": claims.get("name"),
            "provider": "google",
        }

    # See https://github.com/Azure-Samples/ms-identity-python-on-behalf-of/blob/939be02b11f1604814532fdacc2c2eccd198b755/FlaskAPI/helpers/authorization.py#L44
    async def validate_access_token(self, token: str):
        """
        Validate an access token is issued by Entra
        """
        jwks = None
        async for attempt in AsyncRetrying(
            retry=retry_if_exception_type(AuthError),
            wait=wait_random_exponential(min=15, max=60),
            stop=stop_after_attempt(5),
        ):
            with attempt:
                async with aiohttp.ClientSession() as session:
                    async with session.get(url=self.key_url) as resp:
                        resp_status = resp.status
                        if resp_status in [500, 502, 503, 504]:
                            raise AuthError(
                                error=f"Failed to get keys info: {await resp.text()}", status_code=resp_status
                            )
                        jwks = await resp.json()

        if not jwks or "keys" not in jwks:
            raise AuthError("Unable to get keys to validate auth token.", 401)

        rsa_key = None
        issuer = None
        audience = None
        try:
            unverified_claims = jwt.decode(token, options={"verify_signature": False})
            issuer = unverified_claims.get("iss")
            audience = unverified_claims.get("aud")
            rsa_key = await self.create_pem_format(jwks, token)
        except jwt.PyJWTError as exc:
            raise AuthError("Unable to parse authorization token.", 401) from exc
        if not rsa_key:
            raise AuthError("Unable to find appropriate key", 401)

        if not any(pattern.match(issuer or "") for pattern in self._issuer_patterns):
            raise AuthError(f"Issuer {issuer} does not match any trusted issuer pattern", 401)

        if audience not in self.valid_audiences:
            raise AuthError(
                f"Audience {audience} not in {','.join(self.valid_audiences)}",
                401,
            )

        try:
            jwt.decode(token, rsa_key, algorithms=["RS256"], audience=audience, issuer=issuer)
        except jwt.ExpiredSignatureError as jwt_expired_exc:
            raise AuthError("Token is expired", 401) from jwt_expired_exc
        except (jwt.InvalidAudienceError, jwt.InvalidIssuerError) as jwt_claims_exc:
            raise AuthError(
                "Incorrect claims: please check the audience and issuer",
                401,
            ) from jwt_claims_exc
        except Exception as exc:
            raise AuthError("Unable to parse authorization token.", 401) from exc
