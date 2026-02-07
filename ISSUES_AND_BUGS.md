# JuriBot — Issues & Bugs Log

A running record of all issues encountered during development and how they were resolved.
Last updated: 2026-02-07

---

## Table of Contents

1. [Repository Cloning Failures](#1-repository-cloning-failures)
2. [pip install fails — jiter package build error](#2-pip-install-fails--jiter-package-build-error)
3. [azd up fails — space in Windows username](#3-azd-up-fails--space-in-windows-username)
4. [azd up fails — not logged in](#4-azd-up-fails--not-logged-in)
5. [start.ps1 — "No module named quart"](#5-startps1--no-module-named-quart)
6. [Chat returns CredentialUnavailableError](#6-chat-returns-credentialunavailableerror)
7. [start.ps1 — PowerShell parse error (?.ToString)](#7-startps1--powershell-parse-error-tostring)
8. [start.ps1 — "Failed to restore backend python packages"](#8-startps1--failed-to-restore-backend-python-packages)
9. [az search indexer run — command not recognized](#9-az-search-indexer-run--command-not-recognized)
10. [get_indexer_status.py — asyncio.sleep in sync context](#10-get_indexer_statuspy--asynciosleep-in-sync-context)
11. [Citations not reflecting with user data](#11-citations-not-reflecting-with-user-data)
12. [azcopy --flatten flag not supported](#12-azcopy---flatten-flag-not-supported)
13. [flatten_blobs.py — EOFError and BlobNotFound during execution](#13-flatten_blobspy--eoferror-and-blobnotfound-during-execution)
14. [Indexer fails — "Blob not found" after partial flattening](#14-indexer-fails--blob-not-found-after-partial-flattening)
15. [Indexer fails — semicolons in filenames truncate blob paths](#15-indexer-fails--semicolons-in-filenames-truncate-blob-paths)
16. [rename_semicolons.py — DNS resolution failures mid-run](#16-rename_semicolonspy--dns-resolution-failures-mid-run)
17. [pip install — Access denied on .pyd file in venv](#17-pip-install--access-denied-on-pyd-file-in-venv)
18. [Citation parser — regex can't handle nested square brackets](#18-citation-parser--regex-cant-handle-nested-square-brackets)
19. [Citation parser — "too much recursion" with complex regex](#19-citation-parser--too-much-recursion-with-complex-regex)
20. [Citation panel — blank when loading large PDFs](#20-citation-panel--blank-when-loading-large-pdfs)
21. [Backend 500 on /chat/stream — timeout reaching login.microsoftonline.com](#21-backend-500-on-chatstream--timeout-reaching-loginmaborlocrionlineclocom)
22. [Logout redirects to 404 instead of login page](#22-logout-redirects-to-404-instead-of-login-page)
23. [AADSTS90072 — personal Microsoft accounts blocked by tenant-specific authority](#23-aadsts90072--personal-microsoft-accounts-blocked-by-tenant-specific-authority)
24. [403 on API calls after login with personal account — missing Authorization header](#24-403-on-api-calls-after-login-with-personal-account--missing-authorization-header)
25. [Chat and citation panels not responsive on narrow viewports](#25-chat-and-citation-panels-not-responsive-on-narrow-viewports)
26. [Citation panel overlap when chat history panel is open](#26-citation-panel-overlap-when-chat-history-panel-is-open)
27. [Thick scrollbars on mobile stacked layout](#27-thick-scrollbars-on-mobile-stacked-layout)
28. [Google login prompts for Microsoft password instead of Google federation](#28-google-login-prompts-for-microsoft-password-instead-of-google-federation)
29. [Citation loader disappears before document renders](#29-citation-loader-disappears-before-document-renders)
30. [Chat history items missing timestamps](#30-chat-history-items-missing-timestamps)

---

## 1. Repository Cloning Failures

**Symptom:** `git clone` timed out or failed repeatedly.

**Root Cause:** Large repository size and/or slow network connection.

**Fix:** Used shallow clone with extended timeout:
```powershell
git clone --depth 1 https://github.com/Azure-Samples/azure-search-openai-demo.git .
```

**Files Changed:** None

**Status:** Resolved

---

## 2. pip install fails — jiter package build error

**Symptom:**
```
pip install -r app/backend/requirements.txt
ERROR: cannot open file 'msvcrt.lib'
```
The `jiter==0.11.0` package tried to compile from source and failed.

**Root Cause:** Python 3.14 on Windows didn't have a pre-built wheel for `jiter 0.11.0`. Building from source required Rust toolchain and Visual Studio Build Tools linker, which weren't fully configured.

**Fix:** Relaxed the version constraint in `requirements.txt` to allow `jiter 0.12.0` which has a pre-built wheel for Python 3.14 on Windows:
```
# Before
jiter==0.11.0

# After
jiter>=0.11.0,<0.13
```

**Files Changed:**
- `app/backend/requirements.txt`
- `SETUP.md` (added troubleshooting section)

**Status:** Resolved

---

## 3. azd up fails — space in Windows username

**Symptom:**
```
ERROR: 'C:\Users\Ivan' is not recognized as an internal or external command,
operable program or batch file.
```

**Root Cause:** The user's Windows username is "Ivan Gahiire" (contains a space). Azure CLI / Bicep toolchain passes the path unquoted, causing the shell to split it into two tokens.

**Fix:** Created a wrapper script `scripts/azd-up-no-spaces.ps1` that temporarily sets `USERPROFILE` to the 8.3 short path before running `azd up`:
```powershell
$shortPath = (New-Object -ComObject Scripting.FileSystemObject).GetFolder($env:USERPROFILE).ShortPath
$env:USERPROFILE = $shortPath
azd up
```

**Files Changed:**
- `scripts/azd-up-no-spaces.ps1` (new)
- `SETUP.md` (added troubleshooting section with workarounds)

**Status:** Resolved (workaround)

---

## 4. azd up fails — not logged in

**Symptom:**
```
ERROR: not logged in, run `azd auth login` to login
```

**Root Cause:** Azure Developer CLI requires authentication before provisioning.

**Fix:** Run `azd auth login` (or `az login`) before `azd up`.

**Files Changed:** None

**Status:** Resolved

---

## 5. start.ps1 — "No module named quart"

**Symptom:** Backend fails to start with `ModuleNotFoundError: No module named 'quart'`.

**Root Cause:** Consequence of the jiter install failure (issue #2). When pip failed on jiter, subsequent packages (including quart) weren't installed.

**Fix:** Resolved indirectly by fixing the jiter version constraint (issue #2). Once jiter installed successfully, all other packages installed too.

**Files Changed:** Same as issue #2

**Status:** Resolved

---

## 6. Chat returns CredentialUnavailableError

**Symptom:**
```
Error type: <class 'azure.identity._exceptions.CredentialUnavailableError'>
Error type: <class 'azure.core.exceptions.ClientAuthenticationError'>
```

**Root Cause:** The backend used `AzureDeveloperCliCredential` which requires `azd auth login`. The user hadn't run this (or the token expired).

**Fix:** Two-fold solution:
1. Changed the backend to use `DefaultAzureCredential` (tries `az login` first, then `azd auth login`)
2. Added support for API key authentication via `AZURE_SEARCH_API_KEY` and `AZURE_OPENAI_API_KEY_OVERRIDE` environment variables as a fallback

**Files Changed:**
- `app/backend/app.py` (credential setup logic)
- `SETUP.md` (documented both auth methods)

**Status:** Resolved

---

## 7. start.ps1 — PowerShell parse error (?.ToString)

**Symptom:**
```
At D:\Software Builds\RAG Python AI Chat App\app\start.ps1:34 char:103
Unexpected token '?.ToString' in expression or statement.
```

**Root Cause:** The script used PowerShell 7+ null-conditional operator (`?.`) which isn't supported in Windows PowerShell 5.1.

**Fix:** Replaced:
```powershell
# Before (PS 7+ only)
($result | Select-Object -First 1)?.ToString().Trim()

# After (PS 5.1 compatible)
$first = $result | Select-Object -First 1
if ($first) { $first.ToString().Trim() } else { $null }
```

**Files Changed:**
- `app/start.ps1`

**Status:** Resolved

---

## 8. start.ps1 — "Failed to restore backend python packages"

**Symptom:** Script reports "Failed to restore backend python packages" but running `pip install` manually succeeds.

**Root Cause:** `Start-Process -Wait` in PowerShell does not correctly set `$LASTEXITCODE` for the child process. The script was checking `$LASTEXITCODE` which was stale/incorrect.

**Fix:** Modified all `Start-Process` calls to use `-PassThru` and check the `.ExitCode` property:
```powershell
# Before
Start-Process ... -Wait
if ($LASTEXITCODE -ne 0) { ... }

# After
$proc = Start-Process ... -Wait -PassThru
if ($proc.ExitCode -ne 0) { ... }
```
Also improved venv reuse logic to compare Python executable paths and avoid unnecessary re-creation.

**Files Changed:**
- `app/start.ps1`

**Status:** Resolved

---

## 9. az search indexer run — command not recognized

**Symptom:**
```
'indexer' is misspelled or not recognized by the system.
```

**Root Cause:** There is no `az search indexer run` command in Azure CLI. Running indexers requires the Python SDK, not the CLI.

**Fix:** Used the project's built-in Python script instead:
```powershell
.\app\.venv\Scripts\python.exe .\app\backend\setup_cloud_ingestion.py
```

**Files Changed:** None

**Status:** Resolved

---

## 10. get_indexer_status.py — asyncio.sleep in sync context

**Symptom:** Script hangs or errors when using `--watch` mode.

**Root Cause:** Used `asyncio.sleep()` in a synchronous (non-async) script context.

**Fix:**
```python
# Before
import asyncio
asyncio.sleep(30)

# After
import time
time.sleep(30)
```

**Files Changed:**
- `scripts/get_indexer_status.py`

**Status:** Resolved

---

## 11. Citations not reflecting with user data

**Symptom:** Chat answers show supporting content but clicking citations does nothing. Worked with sample data but not with user's own documents.

**Root Cause:** User's documents were stored in subfolders within the blob container (e.g., `Apex Courts/001 Supreme Court of Uganda/downloaded_pdfs/filename.pdf`). The citation system expected files at the container root (flat structure).

**Fix:** Created `scripts/flatten_blobs.py` to move all files from subfolders to the container root using server-side blob copy + delete:
```powershell
.\app\.venv\Scripts\python.exe scripts\flatten_blobs.py --execute --force
```
The script handles:
- Server-side copy (no local download)
- Duplicate filename detection
- Skipping non-document files (logs, etc.)
- Progress reporting

**Files Changed:**
- `scripts/flatten_blobs.py` (new)

**Status:** Resolved

---

## 12. azcopy --flatten flag not supported

**Symptom:**
```
Error: unknown flag: --flatten
```

**Root Cause:** `azcopy copy` does not support `--flatten` for server-to-server (blob-to-blob) copies. This flag doesn't exist.

**Fix:** Replaced the `azcopy` approach with the custom Python script `scripts/flatten_blobs.py` using the Azure Blob Storage SDK.

**Files Changed:**
- `scripts/flatten_blobs.py` (new, replaced azcopy approach)

**Status:** Resolved

---

## 13. flatten_blobs.py — EOFError and BlobNotFound during execution

**Symptom:**
```
EOFError: EOF when reading a line
BlobNotFound errors during copy progress
```

**Root Cause:**
- `EOFError`: Script used `input()` for interactive confirmation, but was piped with `echo y |` which doesn't work reliably with Python's `input()`
- `BlobNotFound`: Files had already been moved by a previous partial run of the script

**Fix:**
- Added `--force` flag to skip interactive confirmation
- Added `-u` flag to Python for unbuffered output
- `BlobNotFound` errors were benign (files already moved)

**Files Changed:**
- `scripts/flatten_blobs.py` (added `--force` argument)

**Status:** Resolved

---

## 14. Indexer fails — "Blob not found" after partial flattening

**Symptom:**
```
Web Api skill response contains errors:
'Blob not found: Apex Courts/001 Supreme Court of Uganda/downloaded_pdfs/00066_Lubega...'
```

**Root Cause:** The indexer was still referencing original subfolder paths for documents that had already been moved to the container root by the flattening script.

**Fix:** Complete the full flattening of all files, then reset and re-run the indexer. The indexer re-scans all blobs and picks up the new flat paths.

**Files Changed:** None (operational fix — re-run indexer after flattening completes)

**Status:** Resolved

---

## 15. Indexer fails — semicolons in filenames truncate blob paths

**Symptom:**
```
Blob not found: 00002_Uganda Moslem Supreme Council...
```
The filename in the error was truncated — missing everything after a semicolon.

**Root Cause:** The document extractor Azure Function (`app/functions/document_extractor/function_app.py`, lines 220-226) uses Python's `urllib.parse.urlparse()` to extract the blob path from the URL. The `;` character is a URL parameter separator in the RFC, so `urlparse` treats everything after `;` as URL parameters, truncating the actual blob path.

**Affected:** 228 out of 23,691 files had semicolons in their names.

**Fix:** Created `scripts/rename_semicolons.py` to rename all affected blobs, replacing `;` with `,`:
```powershell
# Dry run
.\app\.venv\Scripts\python.exe scripts\rename_semicolons.py

# Execute
.\app\.venv\Scripts\python.exe scripts\rename_semicolons.py --execute
```

**Files Changed:**
- `scripts/rename_semicolons.py` (new)

**Status:** Resolved (228/228 files renamed)

---

## 16. rename_semicolons.py — DNS resolution failures mid-run

**Symptom:**
```
ERROR: HTTPSConnection(host='st3heacg6htcb2i.blob.core.windows.net', port=443):
Failed to resolve 'st3heacg6htcb2i.blob.core.windows.net'
([Errno 11001] getaddrinfo failed)
```

**Root Cause:** Transient DNS resolution failure during a long-running script (the script ran for ~30 minutes processing 228 files). Likely a brief network interruption.

**Fix:** Re-ran the script to pick up the 17 remaining files that failed. Second run completed successfully (17/17, 0 failed).

**Files Changed:** None (re-run of existing script)

**Status:** Resolved

---

## 17. pip install — Access denied on .pyd file in venv

**Symptom:**
```
ERROR: Could not install packages due to an OSError: [WinError 5] Access is denied:
'D:\Software Builds\RAG Python AI Chat App\app\.venv\Lib\site-packages\_cffi_backend.cp314-win_amd64.pyd'
```

**Root Cause:** The `_cffi_backend.pyd` (compiled DLL) was locked by another Python process using the same venv (the indexer watcher script `get_indexer_status.py` was running in the background).

**Fix:** Kill all Python processes using the venv before running pip install:
```powershell
Get-Process python* | Where-Object { $_.Path -like "*\.venv*" } | Stop-Process -Force
# Then retry pip install
```

**Files Changed:** None (operational fix)

**Status:** Resolved

---

## 18. Citation parser — regex can't handle nested square brackets

**Symptom:** Citation superscript numbers not appearing in chat answers. Citations treated as plain text.

**Root Cause:** The citation parser in `AnswerParser.tsx` used the regex `/\[([^\]]+)\]/g` to find `[citation]` references. This regex stops at the first `]` it encounters. Legal filenames contain nested brackets like `[2025]`, `[2023]` (year citations), so the regex would match `[00006_Kagimu v Attorney General... [2025]` instead of the full `[00006_Kagimu v Attorney General... [2025] UGCC 4 (27 May 2025).pdf#page=49]`.

**Fix:** Replaced the regex-based `.split()` with a manual bracket-aware parser function `splitOnBracketedCitations()` that tracks bracket depth:
```typescript
const splitOnBracketedCitations = (text: string): string[] => {
    // Walks character by character, tracking bracket depth
    // to correctly match outermost [...] even with nested brackets
};
```

**Files Changed:**
- `app/frontend/src/components/Answer/AnswerParser.tsx`

**Status:** Resolved

---

## 19. Citation parser — "too much recursion" with complex regex

**Symptom:**
```
Unexpected Application Error!
too much recursion
```
Browser crashes on page load with a stack overflow.

**Root Cause:** First fix attempt used a complex regex with nested quantifiers for the citation split:
```javascript
// First attempt (caused infinite recursion):
parsedAnswer.split(/\[((?:[^\[\]]*|\[[^\]]*\])*)\]/g);

// Second attempt (still caused recursion):
parsedAnswer.split(/\[((?:[^\[\]]+|\[[^\]]*\])+)\]/g);
```
Both patterns caused catastrophic backtracking in JavaScript's regex engine when used with `.split()`, because the alternation groups could match in ambiguous ways, creating an exponential number of paths for the engine to try.

**Fix:** Abandoned regex entirely. Replaced with the manual `splitOnBracketedCitations()` parser (see issue #18).

**Files Changed:**
- `app/frontend/src/components/Answer/AnswerParser.tsx`

**Status:** Resolved

---

## 20. Citation panel — blank when loading large PDFs

**Symptom:** Clicking a citation link opens the Citation tab but the PDF viewer area is blank/white.

**Root Cause:** The PDF file was ~98MB. The fetch + blob URL creation + browser PDF rendering took approximately 50 seconds. The panel appeared blank during the download.

**Fix:** No code change needed. The PDF eventually rendered after the download completed. This is expected behavior for very large files. A future improvement could add a loading spinner.

**Files Changed:** None

**Status:** Known behavior (potential future improvement: add loading indicator)

---

## 21. Backend 500 on /chat/stream — timeout reaching login.microsoftonline.com

**Symptom:** `POST /chat/stream` returns HTTP 500. Backend log shows a timeout during the on-behalf-of token exchange.

**Root Cause:** The backend's `ConfidentialClientApplication` was calling `login.microsoftonline.com` to exchange the user token for an Azure Search token. A network/firewall/VPN issue caused the request to hang indefinitely, eventually timing out.

**Fix:** Added an explicit `timeout=30` parameter to the `ConfidentialClientApplication` constructor so the call fails fast instead of hanging forever. Added clearer logging for timeout/connection errors with a hint to check network, VPN, or firewall.

**Files Changed:**
- `app/backend/core/authentication.py` (timeout + logging)

**Status:** Resolved

---

## 22. Logout redirects to 404 instead of login page

**Symptom:** After clicking Logout, the browser navigated to `/login` which returned 404. The app used HashRouter so the frontend expected `/#/login`.

**Root Cause:** Two issues:
1. The backend's `postLogoutRedirectUri` was set to `/` instead of `/login`.
2. The backend didn't serve `index.html` at `/login` (SPA fallback route missing).
3. Even after fixing the backend route, the HashRouter needed the URL to be `/#/login`, but the browser landed at `/login`.

**Fix:**
1. Changed `postLogoutRedirectUri` to `/login` in `authentication.py`.
2. Added a `/login` route in `app.py` that serves `index.html` (SPA fallback).
3. Added a hash-redirect snippet in `index.tsx`: if `pathname === "/login"` and hash isn't `#/login`, set `window.location.hash = "#/login"`.

**Files Changed:**
- `app/backend/core/authentication.py` (postLogoutRedirectUri)
- `app/backend/app.py` (`/login` route)
- `app/frontend/src/index.tsx` (pathname → hash redirect)

**Status:** Resolved

---

## 23. AADSTS90072 — personal Microsoft accounts blocked by tenant-specific authority

**Symptom:**
```
AADSTS90072: User account 'user@yahoo.co.uk' from identity provider 'live.com'
does not exist in tenant 'Mazima College' and cannot access the application...
```

**Root Cause:** The MSAL authority was set to a tenant-specific URL (`https://login.microsoftonline.com/{tenant-id}`). Even though the app registration's `signInAudience` was `AzureADandPersonalMicrosoftAccount`, the tenant-specific authority only allows users that exist in that specific tenant. Personal Microsoft accounts (backed by `live.com`) are not members of the org tenant.

**Fix:**
1. Changed authority from `https://login.microsoftonline.com/{tenant_id}` to `https://login.microsoftonline.com/common` — this allows any Microsoft account (personal or work/school from any tenant).
2. Updated token issuer validation from exact tenant match to regex patterns that accept any tenant:
   - `https://login.microsoftonline.com/{any-guid}/v2.0` (v2 tokens)
   - `https://sts.windows.net/{any-guid}/` (v1 tokens)
3. Updated the JWKS key URL to use the `common` discovery endpoint.
4. Updated the `ConfidentialClientApplication` to use `common` authority for the OBO flow.

**Files Changed:**
- `app/backend/core/authentication.py` (authority, issuer validation, key URL)

**Status:** Resolved

---

## 24. 403 on API calls after login with personal account — missing Authorization header

**Symptom:** Login popup succeeded (user reached the chat page), but all API calls (`/chat/stream`, `/chat_history/sessions`) returned 403. Backend log showed "Authorization header is expected".

**Root Cause:** Two issues:
1. The `loginRequest` scopes were `[".default"]` (later changed to `["openid", "profile", "email"]`), which did NOT include the API scope `api://{server_app_id}/access_as_user`. After login, when `getToken()` called `acquireTokenSilent()` with the API scope, it failed because the user had never consented to that scope.
2. The `getToken()` function's `.catch()` handler silently returned `undefined` when `acquireTokenSilent()` failed, so no token was sent in the Authorization header.

**Fix:**
1. Changed `loginRequest` scopes to `["api://{server_app_id}/access_as_user"]` — the user consents to the API scope during login. MSAL.js automatically adds OIDC scopes (openid, profile, email).
2. Added an `acquireTokenPopup()` fallback in `getToken()`: when `acquireTokenSilent()` fails (e.g. expired token, consent needed), it falls back to an interactive popup.
3. Fixed `Login.tsx` handler: changed `.catch().then()` chain to `.then().catch()` and explicitly set active account from the login result.

**Files Changed:**
- `app/backend/core/authentication.py` (loginRequest scopes)
- `app/frontend/src/authConfig.ts` (getToken popup fallback)
- `app/frontend/src/pages/login/Login.tsx` (handleLogin chain, explicit setActiveAccount)

**Status:** Resolved

---

## 25. Chat and citation panels not responsive on narrow viewports

**Symptom:** On tablet/phone-sized browser windows, the chat messages and the citation/analysis panel remained side-by-side, making both too narrow to use. The citation PDF viewer was especially cramped and its scrollable height was clipped.

**Root Cause:** The `.chatRoot` container used `display: flex` with no explicit `flex-direction`, defaulting to `row`. There were no media queries to stack the panels vertically on narrow screens.

**Fix:** Added responsive CSS:
1. Explicitly set `.chatRoot` to `flex-direction: row` for desktop.
2. Added `@media (max-width: 991px)` breakpoint:
   - `.chatRoot` switches to `flex-direction: column` with `overflow-y: auto`.
   - `.chatContainer` removes fixed `max-height`.
   - `.chatAnalysisPanel` gets `min-height: 85vh`, horizontal padding (`1.5rem`), and `max-height: none` so the citation document is scrollable.
   - `.chatMessageStream` and `.chatMessageGpt` reset `min-width: 0` to prevent horizontal overflow.

**Files Changed:**
- `app/frontend/src/pages/chat/Chat.module.css`

**Status:** Resolved

---

## 26. Citation panel overlap when chat history panel is open

**Symptom:** When the chat history panel (300px sidebar) was opened on desktop, the citation/analysis panel overflowed to the right, overlapping with or extending beyond the visible viewport.

**Root Cause:** The `.chatRoot` container had `margin-left: 300px` when the history panel was open, which shifted the element but did not constrain its width. The flex children (chat + citation) still claimed the full parent width, causing horizontal overflow.

**Previous attempt:** `overflow: hidden` was tried on `.chatRoot` but it clipped interactive content and broke citation click events. This was reverted in favor of `min-width: 0`.

**Fix:** Added `width: calc(100% - 300px)` to `.chatRootWithHistory` alongside the existing `margin-left: 300px`. This explicitly constrains the element's width to the remaining viewport, so the flex children share only the available space. No overflow clipping needed.
- On mobile (`@media (max-width: 991px)`), `.chatRootWithHistory` sets `margin-left: 0` and `width: 100%`.

**Files Changed:**
- `app/frontend/src/pages/chat/Chat.module.css`

**Status:** Resolved

---

## 27. Thick scrollbars on mobile stacked layout

**Symptom:** After adding `overflow-y: auto` to `.chatRoot` for the mobile stacked layout, the scrollbar appeared as a thick default browser scrollbar instead of the thin custom scrollbars used elsewhere.

**Root Cause:** The `scrollbar-width: thin` and `::-webkit-scrollbar` rules were present on other elements but missing from `.chatRoot` within the mobile media query.

**Fix:** Added `scrollbar-width: thin` and matching `::-webkit-scrollbar` rules (6px width, transparent track, subtle thumb) to `.chatRoot` within the `@media (max-width: 991px)` block.

**Files Changed:**
- `app/frontend/src/pages/chat/Chat.module.css`

**Status:** Resolved

---

## 28. Google login prompts for Microsoft password instead of Google federation

**Symptom:** When a Gmail user (e.g. `user@googlemail.com`) clicked "Sign in", the Microsoft login popup asked them to "Set a new password" for a Microsoft account instead of redirecting to Google for authentication.

**Root Cause:** The MSAL authority was set to `https://login.microsoftonline.com/common` to support personal Microsoft accounts. The `common` endpoint checks Microsoft's personal account directory first. If the Gmail address has an associated Microsoft personal account, Microsoft intercepts and prompts for the Microsoft password. Even using a tenant-specific authority with `domainHint: "google.com"` and Entra ID Google federation didn't reliably bypass this -- Microsoft's account.live.com still intercepted the flow.

**Fix:** Abandoned the Entra ID federation approach entirely. Implemented **direct Google Sign-In** using Google Identity Services (GIS):

1. Added `GOOGLE_CLIENT_ID` environment variable.
2. Backend: Added Google token validation (`_validate_google_token`) that fetches Google's JWKS and validates the JWT. Detects Google tokens by their `iss` claim (`accounts.google.com`). Exposes `googleClientId` in the `/auth_setup` response.
3. Frontend: Loads the GIS script (`accounts.google.com/gsi/client`). On the login page, GIS renders its official "Sign in with Google" button. After auth, GIS returns a Google ID token to a callback.
4. Frontend: Stores the Google ID token in `localStorage`. `getToken()` returns it for API calls. `checkLoggedIn()` and `getUsername()` check for Google session. `LogoutButton` clears the Google credential on logout.
5. Google Cloud Console: Added `http://localhost:50505` to Authorized JavaScript Origins and Redirect URIs.

**Key advantage:** No Entra federation or B2B guest invitations required. Any Google account can sign in immediately.

**Files Changed:**
- `.env.auth.local` (`GOOGLE_CLIENT_ID`)
- `app/backend/app.py` (reads/passes `GOOGLE_CLIENT_ID`)
- `app/backend/core/authentication.py` (Google token validation, `googleClientId` in auth_setup)
- `app/frontend/index.html` (GIS script tag)
- `app/frontend/src/googleAuth.ts` (new -- credential storage utilities)
- `app/frontend/src/types/google-accounts.d.ts` (new -- GIS TypeScript types)
- `app/frontend/src/authConfig.ts` (`googleClientId` export, Google-aware `getToken`/`checkLoggedIn`/`getUsername`)
- `app/frontend/src/pages/login/Login.tsx` (GIS initialization + Google button)
- `app/frontend/src/pages/login/Login.module.css` (Google button container)
- `app/frontend/src/components/LogoutButton/LogoutButton.tsx` (Google logout handling)

**Status:** Resolved

---

## 29. Citation loader disappears before document renders

**Symptom:** After the citation progress bar reached 100%, it disappeared immediately, leaving a blank area for several seconds while the PDF rendered in the browser's iframe. Users received no visual feedback during this "rendering gap" and assumed the app was broken.

**Root Cause:** The `fetchCitation` function set `citationLoading = false` and `citationProgress = null` in its `finally` block as soon as the download completed. The render logic `{citationLoading ? loader : citation ? content : null}` immediately swapped from loader to content. However, the `<iframe>` element needed additional time to parse and render the PDF, during which the screen appeared blank.

**Fix:** Added an `iframeLoaded` state variable to track whether the iframe has finished rendering:
1. `iframeLoaded` is set to `false` when a new citation fetch starts.
2. The `<iframe>` element has an `onLoad` handler that sets `iframeLoaded = true`.
3. The loader stays visible with "Rendering document..." text at 100% progress while `iframeLoaded` is `false`.
4. The iframe is rendered off-screen (`position: absolute; left: -9999px`) during loading and snapped into view once loaded, so the browser can render the PDF in the background.
5. Progress bar height increased from 0.25rem to 6px for better visibility.
6. Progress labels improved: "Downloading... X%" during fetch, "Rendering document..." during iframe load.

**Files Changed:**
- `app/frontend/src/components/AnalysisPanel/AnalysisPanel.tsx` (`iframeLoaded` state, `onLoad` handler, two-phase loader)
- `app/frontend/src/components/AnalysisPanel/AnalysisPanel.module.css` (increased progress bar height)

**Status:** Resolved

---

## 30. Chat history items missing timestamps

**Symptom:** Chat history entries in the sidebar showed only the chat title with no indication of when the conversation took place. Users could not distinguish between similarly-titled chats.

**Root Cause:** The `timestamp` field was stored in Cosmos DB (epoch milliseconds) and present in the `HistoryData` TypeScript interface, but the `HistoryItem` component only rendered the `title` -- the timestamp was used only for grouping (Today, Yesterday, etc.) and never displayed on individual items.

**Fix:** Added a `formatTimestamp()` helper function and rendered the formatted timestamp below each chat title:
- Today: shows time only ("2:30 PM")
- Yesterday: "Yesterday 2:30 PM"
- This year: "Jan 15 2:30 PM"
- Older: "Jan 15, 2025 2:30 PM"

Styled in a smaller (`0.75rem`), muted gray (`#9ca3af`) font below the title.

**Files Changed:**
- `app/frontend/src/components/HistoryItem/HistoryItem.tsx` (`formatTimestamp` helper + timestamp rendering)
- `app/frontend/src/components/HistoryItem/HistoryItem.module.css` (`.historyItemTimestamp` style)

**Status:** Resolved

---

## Patterns & Lessons Learned

### Common Themes
1. **Windows path handling** — Spaces in paths/usernames cause issues across multiple tools (azd, Bicep, PowerShell). Always test with paths containing spaces.
2. **Python version compatibility** — Python 3.14 is very new; many packages lack pre-built wheels. Python 3.11 or 3.12 are safer choices for production.
3. **File locking on Windows** — `.pyd` files (compiled DLLs) get locked by running processes. Always stop processes before reinstalling packages.
4. **Special characters in filenames** — Semicolons, ampersands, brackets, and spaces in blob filenames cause issues across URL parsing, regex matching, and HTTP headers. Sanitize filenames early.
5. **Large-scale blob operations** — Server-side blob copy is preferred over downloading locally. Always include `--force` / non-interactive modes for long-running scripts. Handle transient network errors with retry logic.
6. **Regex in JavaScript** — Complex patterns with nested quantifiers and alternation cause catastrophic backtracking. Manual parsers are more reliable for non-trivial bracket matching.
7. **MSAL authority matters** — Tenant-specific authority (`/tenantid`) blocks all external accounts. Use `/common` for multi-tenant + personal accounts. Always pair this with multi-tenant issuer validation on the backend.
8. **Token scopes must align** — If the login request doesn't include the API scope, `acquireTokenSilent()` will fail later because the user never consented. Always include API scopes in the login request or add an interactive fallback.
9. **SPA routing with HashRouter** — When the backend serves `index.html` at a path like `/login`, HashRouter doesn't see it. You need a pathname-to-hash redirect (`/login` → `#/login`) for SPA fallback routes.
10. **Responsive layout** — Always add media queries for narrow viewports early. Side-by-side panels that work on desktop become unusable on tablets/phones.
11. **Direct Google OAuth > Entra federation** — Entra ID Google federation requires B2B guest invitations and doesn't scale for public apps. Direct Google Sign-In via Google Identity Services (GIS) is simpler, works for any Google account, and doesn't require Entra configuration. The backend validates Google ID tokens using Google's JWKS.
12. **Flex overflow fix** — When adding `margin-left` to a flex container (e.g. for a sidebar), pair it with an explicit `width: calc(100% - Xpx)` to constrain the element. `min-width: 0` on flex children helps, but doesn't prevent overflow when the parent itself isn't width-constrained. Avoid `overflow: hidden` on flex parents as it can clip interactive content.
13. **Custom scrollbar consistency** — When adding `overflow-y: auto` to new elements, remember to also add `scrollbar-width: thin` and `::-webkit-scrollbar` rules for consistency with the rest of the UI.
14. **Iframe rendering gap** — When loading content into an `<iframe>` (e.g. PDFs), the blob URL may be ready but the iframe takes additional seconds to parse and render the document. Use the iframe's `onLoad` event to track rendering completion and keep a progress indicator visible during the gap.
15. **Display existing data** — Before adding new features, check if relevant data is already being stored. Timestamps were already in the Cosmos DB data model and TypeScript interfaces but simply weren't rendered in the UI.

### Prevention Checklist
- [ ] Test with Windows paths containing spaces
- [ ] Use pre-built Python wheels (avoid compiling from source)
- [ ] Sanitize blob filenames before upload (remove `;`, limit `[]` usage)
- [ ] Kill background processes before venv operations
- [ ] Add `--force` flags to all batch scripts
- [ ] Prefer manual parsers over complex regex for nested structures
- [ ] Add loading indicators for operations that may take > 5 seconds
- [ ] Use `common` authority when supporting personal + org Microsoft accounts
- [ ] Include API scopes in MSAL login request; add `acquireTokenPopup` fallback
- [ ] Add SPA fallback routes on the backend for all frontend-routed paths
- [ ] Test responsive layout at 768px and 992px breakpoints
- [ ] Use direct OAuth (GIS) for Google Sign-In instead of Entra federation
- [ ] Pair `margin-left` with `width: calc(100% - Xpx)` on flex containers for sidebar push layouts
- [ ] Match scrollbar styles (`scrollbar-width: thin`, `::-webkit-scrollbar`) on all scrollable elements
- [ ] Use iframe `onLoad` to track rendering completion; keep loaders visible until content is actually rendered
- [ ] Check if data fields already exist in the model before assuming new backend work is needed
