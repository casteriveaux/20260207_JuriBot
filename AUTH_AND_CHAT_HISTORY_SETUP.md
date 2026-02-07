# Auth + Chat History Setup

This guide enables **user login** (Microsoft Entra ID) and **per-user chat history** (Azure Cosmos DB) in the JuriBot RAG app. The app already includes the code; you need to configure Azure and set environment variables.

---

## What the app already has

- **Frontend:** Dedicated login page with app logo and separate **"Sign in with Microsoft"** and **"Sign in with Google"** buttons; MSAL.js popup login; Logout button + username in header; route protection via `RequireAuth`.
- **Backend:** Entra ID token validation (on-behalf-of flow) with **`common` authority** for Microsoft accounts and **tenant-specific authority** for Google-federated B2B guests, `/auth_setup` and `/config` endpoints, Cosmos DB blueprint for chat history.
- **Infra:** Bicep parameters `useAuthentication`, `useChatHistoryCosmos`; when both are true, Cosmos DB is created and backend gets the required env vars.

Once enabled:

- Users sign in with **Microsoft** (work/school or personal) or **Google** (via Entra ID federation).
- The app shows a **dedicated login page** with the JuriBot logo; the chat UI is behind login.
- After login, the header shows the **Logout** button with the signed-in user's email.
- Chat sessions are stored in Cosmos DB keyed by user (`entra_oid`).
- The **Chat history** button in the UI lists and restores past sessions (when Cosmos is enabled and user is logged in).

---

## 1. Azure Entra ID app registration(s)

You need **two** app registrations (or one app with both SPA and API roles, depending on sample pattern):

### 1.1 Client app (SPA -- frontend)

Used by the browser for sign-in (MSAL).

1. **Azure Portal** > **Microsoft Entra ID** > **App registrations** > **New registration**.
2. **Name:** e.g. `JuriBot-Web-Client`.
3. **Supported account types:** "Accounts in any organizational directory and personal Microsoft accounts" (required for personal + Google accounts).
4. **Redirect URI:**
   - Platform: **Single-page application (SPA)**
   - URI: `http://localhost:50505/redirect` for local dev; add your production URL when you deploy.
5. **Register**. Note the **Application (client) ID** -- this is **AZURE_CLIENT_APP_ID**.

### 1.2 Server app (backend API)

Used by the backend to validate tokens and call Azure Search on behalf of the user.

1. **App registrations** > **New registration**.
2. **Name:** e.g. `JuriBot-Web-API`.
3. **Supported account types:** same as client app.
4. **Redirect URI:** leave blank (no redirect for backend).
5. **Register**. Note the **Application (client) ID** -- this is **AZURE_SERVER_APP_ID**.

6. **Expose an API:**
   - **Application ID URI:** Set (e.g. `api://<AZURE_SERVER_APP_ID>`).
   - **Add a scope:**
     - Scope name: `access_as_user`
     - Who can consent: **Admins and users**
     - Save.

7. **API permissions:**
   - Add permission > **Microsoft Graph** > **OpenId permissions:** `openid`, `profile` (for sign-in).
   - If you use Azure AI Search with token-based access, add the appropriate scope (e.g. Azure Search).

8. **Certificates & secrets:**
   - **New client secret** > description + expiry > **Add**.
   - Copy the **Value** once (it's the **AZURE_SERVER_APP_SECRET**).

### 1.3 Allow the client app to call the server API

1. Open the **server** app registration > **Expose an API** > **Add a client application**.
2. **Client ID:** paste the **client** app's Application (client) ID.
3. Check the scope `access_as_user` (or whatever you created).
4. Save.

### 1.4 Add Google Sign-In (direct OAuth -- no Entra federation required)

This lets any Gmail user sign in directly via Google OAuth. No B2B guest invitations needed -- any Google account can sign in immediately.

#### Step 1: Create a Google OAuth Client ID

1. Go to [Google Cloud Console](https://console.cloud.google.com/).
2. Create a new project (or select an existing one).
3. **APIs & Services > OAuth consent screen** > choose **External** > fill in app name and email > Save.
4. **APIs & Services > Credentials > + Create Credentials > OAuth client ID**:
   - Application type: **Web application**
   - Name: e.g. `JuriBot Google Sign-In`
   - **Authorized JavaScript origins:** `http://localhost:50505` (add your production URL when you deploy)
   - **Authorized redirect URIs:** `http://localhost:50505` (add your production URL when you deploy)
5. Click **Create**. Copy the **Client ID**.

#### Step 2: Set the environment variable

Add to `.env.auth.local` (or your deployment environment):
```
GOOGLE_CLIENT_ID=your-google-client-id.apps.googleusercontent.com
```

#### How it works

The login page shows **"Sign in with Microsoft"** and a Google-branded **"Sign in with Google"** button (rendered by Google Identity Services).

- **Sign in with Microsoft** uses MSAL.js with the `common` authority. Supports personal and work/school Microsoft accounts.
- **Sign in with Google** uses Google Identity Services (GIS) directly. The user authenticates with Google, which returns a Google ID token (JWT). The frontend stores the token and sends it in `Authorization: Bearer` headers for API calls.

The backend detects Google tokens by checking the `iss` claim (`accounts.google.com`), validates them against Google's JWKS, and uses the Google `sub` claim as the user identifier for Cosmos DB chat history.

**No Entra federation or B2B guest invitations are required.** Any Google account can sign in immediately.

---

## 2. Enable auth and Cosmos in deployment

### 2.1 Set environment / parameters

Use **azd** environment variables (they map to Bicep parameters). From the project root:

```powershell
# Enable authentication
azd env set AZURE_USE_AUTHENTICATION true
azd env set AZURE_CLIENT_APP_ID "<client-app-application-id>"
azd env set AZURE_SERVER_APP_ID "<server-app-application-id>"
azd env set AZURE_SERVER_APP_SECRET "<server-app-client-secret-value>"
azd env set AZURE_TENANT_ID "<your-tenant-id>"
azd env set AZURE_AUTH_TENANT_ID "<your-tenant-id>"

# Optional: allow unauthenticated read for public documents
azd env set AZURE_ENABLE_UNAUTHENTICATED_ACCESS true

# Enable Cosmos DB chat history (requires auth)
azd env set USE_CHAT_HISTORY_COSMOS true
```

**Tenant ID:** Azure Portal > Microsoft Entra ID > **Overview** > **Tenant ID**.

If you use a **custom Bicep parameters file**, set:

- `useAuthentication`: `true`
- `useChatHistoryCosmos`: `true`
- `serverAppId`, `clientAppId`, `serverAppSecret`, `tenantId` (and `tenantIdForAuth` if different).

### 2.2 Deploy

```powershell
azd up
```

When both `useAuthentication` and `useChatHistoryCosmos` are true, the Bicep template creates a Cosmos DB account, database, and container (`chat-database`, `chat-history-v2`) and passes the connection details to the backend.

---

## 3. Local development with auth + chat history

1. **Use the same Entra apps** (redirect URI must include `http://localhost:50505/redirect` for the client app).

2. **One-time setup:**
   - Copy **`.env.auth.local.example`** to **`.env.auth.local`** and fill in the Entra ID variables (and optional Cosmos vars if you want chat history).
   - Optional Cosmos for local: run **`.\scripts\create-cosmos-for-local.ps1`** to create a Cosmos account, database, and container with the required composite partition key. Then set `USE_CHAT_HISTORY_COSMOS=true` and the Cosmos variables in `.env.auth.local`. The script prints the exact values and an `az cosmosdb sql role assignment create` command so your user (e.g. `az login`) can access Cosmos.

3. **Start the app with auth:**
   - Run **`.\scripts\start-local-with-auth.ps1`** from the repo root. This loads `azd env`, then `.env.auth.local`, then starts the backend at http://localhost:50505.
   - Or run `.\app\start.ps1` and ensure auth (and Cosmos) env vars are set (e.g. via `.env.auth.local` or manually).

4. Open http://localhost:50505, sign in with Microsoft (or Google if configured), and use chat. If Cosmos is enabled, the **Chat history** button will list and restore sessions.

---

## 4. Multi-account authentication

The app supports two independent sign-in methods:

| Button | Provider | Who can sign in |
|--------|----------|----------------|
| **Sign in with Microsoft** | MSAL.js (`common` authority) | Personal Microsoft accounts, work/school accounts from any tenant |
| **Sign in with Google** | Google Identity Services (direct OAuth) | Any Google/Gmail account |

### How it works

- **Microsoft:** MSAL.js with `common` authority. Token validation accepts issuers from any tenant using regex patterns. The `loginRequest` includes the API scope so consent is granted upfront. `getToken()` falls back to `acquireTokenPopup()` if `acquireTokenSilent()` fails.
- **Google:** Google Identity Services (GIS) library renders Google's official sign-in button. After the user authenticates with Google, GIS returns a Google ID token (JWT). The token is stored in `localStorage` and sent in `Authorization: Bearer` headers. The backend detects Google tokens by their `iss` claim, validates them against Google's JWKS endpoint, and uses the Google `sub` as the user identifier.

### Token handling

| Provider | Token type | Lifetime | Refresh |
|----------|-----------|----------|---------|
| Microsoft | Entra access token | ~1 hour | MSAL `acquireTokenSilent()` with automatic refresh |
| Google | Google ID token | ~1 hour | User re-authenticates via GIS when expired |

If you only want org users, change the authority back to your tenant-specific URL in `authentication.py` and remove `GOOGLE_CLIENT_ID`.

---

## 5. Login page and routing

The app uses a **dedicated login page** (`/login`) instead of inline login in the header:

- **Login page** (`app/frontend/src/pages/login/Login.tsx`): Shows the app logo, title, "Sign in with Microsoft" button, and Google's official "Sign in with Google" button (rendered by GIS).
- **Microsoft login**: Uses MSAL.js `loginPopup()` with the `common` authority. Supports personal and work/school Microsoft accounts.
- **Google login**: Uses Google Identity Services. GIS renders its own button and handles the OAuth popup. Returns a Google ID token to the frontend callback.
- **Route protection** (`RequireAuth`): The chat UI at `/` is wrapped in `RequireAuth`; unauthenticated users are redirected to `/login`.
- **Logout**: The header shows a Logout button with the user's email. After logout, the user is redirected to `/login`.
- **SPA fallback**: The backend serves `index.html` at `/login` so direct navigation works. A hash redirect in `index.tsx` ensures the HashRouter sees `#/login`.

---

## 6. Verify

- **Login page:** Navigate to http://localhost:50505 -- you should see the login page with the app logo and two login buttons.
- **Microsoft login:** Click "Sign in with Microsoft" -- a Microsoft popup opens. You can use work/school or personal accounts.
- **Google login:** Click "Sign in with Google" -- a Google consent popup opens. Any Google account can sign in; no B2B invitation needed.
- **Header:** After login, header shows **Logout** + your email address.
- **Config:** `GET /config` returns `showChatHistoryCosmos: true` when Cosmos is enabled.
- **Chat history:** After at least one chat, **Chat history** opens a panel with past sessions; selecting one loads that conversation.

---

## 7. Troubleshooting

| Issue | Check |
|-------|--------|
| "Authorization header is expected" (403) | Frontend must send `Authorization: Bearer <token>`. Ensure `useLogin` is true (from `/auth_setup`) and MSAL is initialized. Check browser console for `acquireTokenSilent` errors. |
| "Unable to parse authorization token" | Redirect URI in Entra client app must exactly match the app (e.g. `http://localhost:50505/redirect`). Server app must expose `api://<server-app-id>/access_as_user` and client app must be authorized for that scope. |
| AADSTS90072 -- personal account blocked | Authority is set to a tenant-specific URL. Change to `common` in `authentication.py`. See [Issue #23](ISSUES_AND_BUGS.md#23-aadsts90072--personal-microsoft-accounts-blocked-by-tenant-specific-authority). |
| 403 after successful login | `acquireTokenSilent` is failing. Check that `loginRequest` scopes include the API scope. Check browser console for errors. See [Issue #24](ISSUES_AND_BUGS.md#24-403-on-api-calls-after-login-with-personal-account--missing-authorization-header). |
| "Chat history not enabled" | Backend: `USE_CHAT_HISTORY_COSMOS=true`, `AZURE_COSMOSDB_ACCOUNT`, `AZURE_CHAT_HISTORY_DATABASE`, `AZURE_CHAT_HISTORY_CONTAINER` set. Frontend: `showChatHistoryCosmos` from `/config`; history only shown when `useLogin && showChatHistoryCosmos`. |
| Cosmos "Partition key" / 400 | Container must use composite partition key `/entra_oid`, `/session_id` as in the Bicep template. |
| Timeout on /chat/stream (500) | Backend can't reach `login.microsoftonline.com`. Check network, VPN, or firewall. See [Issue #21](ISSUES_AND_BUGS.md#21-backend-500-on-chatstream--timeout-reaching-loginmaborlocrionlineclocom). |
| `/login` returns 404 after logout | Backend must serve `index.html` at `/login`. Check `app.py` has the `/login` SPA fallback route. |

For more on the sample's auth flow, see the repo's [Login and ACL](docs/login_and_acl.md) (if present) and [Entra ID app registration](https://learn.microsoft.com/entra/identity-platform/quickstart-register-app).

---

## 8. Key files

| File | Purpose |
|------|---------|
| `app/backend/core/authentication.py` | Authority (`common`), issuer validation, token exchange, Google token validation, MSAL config for client |
| `app/backend/app.py` | Auth setup, `/auth_setup` endpoint, `/login` SPA fallback route |
| `app/frontend/src/authConfig.ts` | MSAL config, `getToken()` with popup fallback, `checkLoggedIn()` |
| `app/frontend/src/pages/login/Login.tsx` | Dedicated login page |
| `app/frontend/src/components/RequireAuth.tsx` | Route protection (redirects to `/login` if not logged in) |
| `app/frontend/src/components/LogoutButton/` | Logout button + username display |
| `app/frontend/src/index.tsx` | Router setup, MSAL initialization, pathname-to-hash redirect |
| `app/frontend/src/layoutWrapper.tsx` | Login context provider, login state management |
| `.env.auth.local.example` | Template for local auth environment variables |
| `scripts/start-local-with-auth.ps1` | Start backend with auth env vars for local dev |
| `scripts/create-cosmos-for-local.ps1` | Create Cosmos DB for local chat history |
