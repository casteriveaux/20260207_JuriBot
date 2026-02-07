# JuriBot -- Customizations & New Features

A record of all customizations and new features added to the base Azure Search OpenAI Chat demo.
Last updated: 2026-02-07

---

## Table of Contents

1. [Dedicated Login Page](#1-dedicated-login-page)
2. [Multi-Account Authentication (Microsoft + Google)](#2-multi-account-authentication-microsoft--google)
3. [Custom Logo and Branding](#3-custom-logo-and-branding)
4. [Responsive Layout (Tablet/Phone Support)](#4-responsive-layout-tabletphone-support)
5. [Citation Parser -- Nested Bracket Support](#5-citation-parser--nested-bracket-support)
6. [Citation Panel -- Progress Bar for Large PDFs](#6-citation-panel--progress-bar-for-large-pdfs)
7. [Thin Scrollbars](#7-thin-scrollbars)
8. [Local Development with Auth](#8-local-development-with-auth)
9. [Chat History Timestamps](#9-chat-history-timestamps)
10. [Dark Mode Toggle](#10-dark-mode-toggle)

---

## 1. Dedicated Login Page

**What:** The app now has a standalone login page at `/login` instead of inline login elements in the header.

**Why:** Provides a cleaner UX -- the chat UI is fully behind authentication, and users land on a branded page with the app logo and a clear Sign in button.

**How it works:**
- `Login.tsx` renders the login page with the app logo, title, subtitle, and two login buttons: **"Sign in with Microsoft"** and **"Sign in with Google"**.
- Each button triggers a different MSAL popup flow (see [Multi-Account Authentication](#2-multi-account-authentication-microsoft--google)).
- `RequireAuth` wraps the chat route; unauthenticated users are redirected to `/login`.
- After login, users are navigated to `/` (the chat page).
- After logout, users are redirected back to `/login`.
- The backend serves `index.html` at `/login` (SPA fallback) and a hash redirect in `index.tsx` ensures the HashRouter sees `#/login`.

**Files:**
- `app/frontend/src/pages/login/Login.tsx` (new)
- `app/frontend/src/pages/login/Login.module.css` (new)
- `app/frontend/src/components/RequireAuth.tsx` (new)
- `app/frontend/src/components/LogoutButton/` (new -- header logout button + username)
- `app/frontend/src/index.tsx` (router, hash redirect)
- `app/frontend/src/layoutWrapper.tsx` (login context)
- `app/backend/app.py` (`/login` route)
- `app/backend/core/authentication.py` (`postLogoutRedirectUri`)

---

## 2. Multi-Account Authentication (Microsoft + Google)

**What:** Users can sign in with:
- **Work/school Microsoft accounts** (any Azure AD tenant)
- **Personal Microsoft accounts** (Outlook, Hotmail, Xbox, Yahoo, etc.)
- **Google/Gmail accounts** (via Entra ID External Identities federation)

**Why:** The base demo only supported accounts from a single Azure AD tenant. JuriBot is intended for a broader audience.

**How it works:**

### Microsoft Sign-In (MSAL.js)
- Uses the `common` authority (`https://login.microsoftonline.com/common`). Supports personal Microsoft accounts and work/school accounts from any tenant.
- Backend token validation uses regex patterns to accept issuers from any tenant.
- The `loginRequest` scopes include the API scope so the user consents during login.
- `getToken()` has an `acquireTokenPopup()` fallback when `acquireTokenSilent()` fails.

### Google Sign-In (Direct OAuth)
- Uses Google Identity Services (GIS) library loaded from `accounts.google.com/gsi/client`.
- GIS renders Google's official "Sign in with Google" button on the login page.
- After authentication, GIS returns a Google ID token (JWT) to the frontend.
- The token is stored in `localStorage` and sent as `Authorization: Bearer` on API calls.
- The backend detects Google tokens by their `iss` claim (`accounts.google.com`), validates them against Google's JWKS endpoint, and uses the Google `sub` as the user identifier.
- **No Entra federation or B2B guest invitations required.** Any Google account can sign in immediately.
- See [AUTH_AND_CHAT_HISTORY_SETUP.md](AUTH_AND_CHAT_HISTORY_SETUP.md#14-add-google-sign-in-direct-oauth----no-entra-federation-required) for setup steps.

**Files:**
- `app/backend/core/authentication.py` (common authority, issuer patterns, Google token validation, `googleClientId` in auth_setup)
- `app/frontend/src/authConfig.ts` (`getToken` with Google credential check, `googleClientId` export)
- `app/frontend/src/googleAuth.ts` (Google credential storage/retrieval/expiry utilities)
- `app/frontend/src/types/google-accounts.d.ts` (TypeScript types for GIS)
- `app/frontend/src/pages/login/Login.tsx` (MSAL button + GIS-rendered Google button)
- `app/frontend/src/pages/login/Login.module.css` (Google button container)
- `app/frontend/src/components/LogoutButton/LogoutButton.tsx` (Google logout handling)
- `app/frontend/index.html` (GIS script tag)
- `scripts/auth_init.py` (`signInAudience: AzureADandPersonalMicrosoftAccount`, `requestedAccessTokenVersion: 2`)

---

## 3. Custom Logo and Branding

**What:** The generic Fluent UI sparkle icon has been replaced with a custom JuriBot logo throughout the app.

**Changes:**
- **App logo SVG** (`app/frontend/src/assets/applogo.svg`): Custom JuriBot logo used on the login page, empty chat state, and AI answer bubbles.
- **Favicon** (`app/frontend/public/favicon.ico`): Custom favicon for browser tabs.
- **AI answer bubble** (`app/frontend/src/components/Answer/AnswerIcon.tsx`): Changed from `Sparkle28Filled` (Fluent icon) to `<img src={appLogo} />` (28x28) so chat responses show the app logo.

**Files:**
- `app/frontend/src/assets/applogo.svg` (replaced)
- `app/frontend/public/favicon.ico` (replaced)
- `app/frontend/src/components/Answer/AnswerIcon.tsx` (custom logo instead of Fluent icon)

---

## 4. Responsive Layout (Tablet/Phone Support)

**What:** The chat UI and citation/analysis panel now stack vertically on narrow viewports (< 992px) instead of staying side-by-side.

**Why:** On tablet or phone-sized screens, the side-by-side layout made both panels too narrow to be usable -- especially the citation PDF viewer.

**How it works:**
- Added `@media (max-width: 991px)` CSS breakpoint in `Chat.module.css`:
  - `.chatRoot` switches from `flex-direction: row` to `column`.
  - `.chatContainer` removes fixed `max-height` so chat messages flow naturally.
  - `.chatAnalysisPanel` gets `min-height: 85vh` with `1.5rem` horizontal padding, `max-height: none`, so the citation viewer is scrollable and spacious.
  - `.chatMessageStream` and `.chatMessageGpt` reset `min-width: 0` to prevent horizontal overflow.
- The entire stacked layout scrolls via `overflow-y: auto` on `.chatRoot`.

**Chat history panel overlap fix:**
- On desktop, when the history panel (Fluent UI `Panel`, 300px wide) is open, `.chatRootWithHistory` applies `margin-left: 300px` **and** `width: calc(100% - 300px)` to push the main content right and constrain its width to the remaining viewport. Without the explicit width constraint, the flex children (chat + citation) would still claim the full viewport width and overflow horizontally.
- On mobile (`@media (max-width: 991px)`), `.chatRootWithHistory` sets `margin-left: 0` and `width: 100%` so the history panel overlays instead of pushing content off-screen.
- Note: `overflow: hidden` was tried previously but broke citation click events. The `width: calc()` approach avoids this by preventing overflow from occurring in the first place.

**Files:**
- `app/frontend/src/pages/chat/Chat.module.css`
- `app/frontend/src/pages/chat/Chat.tsx` (conditional `.chatRootWithHistory` class)

---

## 5. Citation Parser -- Nested Bracket Support

**What:** The citation parser now correctly handles legal filenames with nested square brackets (e.g. `[2025]`, `[2023]` year citations inside the filename).

**Why:** Legal document filenames like `00006_Kagimu v Attorney General [2025] UGCC 4.pdf` contain `[year]` patterns that broke the original regex-based parser.

**How it works:**
- Replaced the regex `.split(/\[([^\]]+)\]/g)` with a manual `splitOnBracketedCitations()` function that tracks bracket depth character by character.
- Correctly matches the outermost `[...]` even when inner brackets are present.

**Files:**
- `app/frontend/src/components/Answer/AnswerParser.tsx`

---

## 6. Citation Panel -- Spinner and PDF Loading

**What:** The citation panel shows a **spinner** with "Loading document..." while PDFs and other documents are fetched. PDFs and iframe-rendered content are loaded by **fetching with auth** and creating a blob URL, then setting the iframe `src` to that URL so the document displays once the download completes.

**Why:** A spinner gives clear loading feedback without the complexity of a percentage progress bar. Fetch-then-blob is reliable across environments; a token-URL (lazy-stream) approach was tried but led to "Failed to get content URL" in some setups, so the current implementation uses the standard authenticated fetch.

**How it works:**
- **PDFs and iframe types:** The frontend fetches the citation URL with the normal `Authorization` header, reads the response into a blob, creates an object URL, and sets the iframe `src` to it. A spinner is shown while loading and until the iframe fires `onLoad`.
- **Images** (png, jpg, jpeg) are fetched the same way and displayed via a blob URL.
- **Markdown** uses the existing `MarkdownViewer` with the citation URL.
- **Error messages** use a theme-aware color (`--error-text`: red in light mode, lighter red in dark mode) so they remain readable in both themes.
- **Pivot tabs** (Thought Process, Supporting Content, Citation) use `--text-primary` and `--citation-text` so the tab titles are visible in dark mode.

**Files:**
- `app/frontend/src/components/AnalysisPanel/AnalysisPanel.tsx` (fetch + blob URL, spinner)
- `app/frontend/src/components/AnalysisPanel/AnalysisPanel.module.css` (citation error color, Pivot tab overrides)
- `app/frontend/src/index.css` (`--error-text` for light/dark)

---

## 7. Thin Scrollbars

**What:** All scrollable areas use thin, unobtrusive scrollbars instead of the thick browser defaults.

**Why:** Thick scrollbars consume valuable horizontal space, especially on narrow viewports. Thin scrollbars are modern and less visually intrusive.

**How it works:**
- `scrollbar-width: thin` (Firefox) and `::-webkit-scrollbar` with `width: 6px` (Chrome/Edge) are applied to scrollable elements.
- Applied to: `.chatRoot` (mobile stacked layout), `.tCodeBlock`, `.tList` (thought process panels), and other scrollable containers.

**Files:**
- `app/frontend/src/pages/chat/Chat.module.css` (`.chatRoot` in mobile media query)
- `app/frontend/src/components/AnalysisPanel/AnalysisPanel.module.css` (thought process code blocks)

---

## 8. Local Development with Auth

**What:** Scripts and configuration for running the full auth + chat history stack locally without deploying to Azure.

**Components:**
- **`.env.auth.local.example`**: Template for auth environment variables.
- **`scripts/start-local-with-auth.ps1`**: Loads azd env + `.env.auth.local`, starts the backend on port 50505.
- **`scripts/create-cosmos-for-local.ps1`**: Creates a Cosmos DB account/database/container in an existing resource group for local chat history.
- **`scripts/cosmos-chat-history-container.bicep`**: Bicep template for the chat history container with composite partition key.
- **`app/backend/load_azd_env.py`**: `load_dotenv_auth_local()` function that loads `.env.auth.local` into the Python process.

See [AUTH_AND_CHAT_HISTORY_SETUP.md](AUTH_AND_CHAT_HISTORY_SETUP.md#3-local-development-with-auth--chat-history) for full setup instructions.

---

## 9. Chat History Timestamps

**What:** Each chat history item now displays a human-readable timestamp below the title, showing when the conversation was started.

**Why:** Without timestamps, users could not distinguish between similarly-titled chats or know when a conversation took place. The existing grouping labels (Today, Yesterday, Last 7 days, etc.) provide general context, but individual timestamps give precise information.

**How it works:**
- The `timestamp` field (epoch milliseconds) was already stored in Cosmos DB and present in the data model, but was only used for grouping -- not displayed.
- A `formatTimestamp()` helper converts the epoch value to a readable format:
  - **Today:** "2:30 PM"
  - **Yesterday:** "Yesterday 2:30 PM"
  - **This year:** "Jan 15 2:30 PM"
  - **Older:** "Jan 15, 2025 2:30 PM"
- The timestamp is rendered below the chat title in a smaller, muted font (`0.75rem`, `#9ca3af`).

**Chat history persistence:** All chat sessions are stored indefinitely in Cosmos DB. There is no TTL (time-to-live) configured on the container, no expiration logic in code, and no hard limit on the number of sessions returned (pagination with continuation tokens is used). Sessions persist across days, weeks, and months until manually deleted by the user.

**Files:**
- `app/frontend/src/components/HistoryItem/HistoryItem.tsx` (`formatTimestamp` helper + timestamp rendering)
- `app/frontend/src/components/HistoryItem/HistoryItem.module.css` (`.historyItemTimestamp` style)

---

## 10. Dark Mode Toggle

**What:** A dark mode toggle button is available in the chat toolbar, right next to the "Clear Chat" button. Users can switch between light and dark themes with one click.

**Why:** Dark mode reduces eye strain in low-light environments, is widely expected in modern web apps, and provides a more comfortable reading experience for extended use.

**How it works:**

### CSS Custom Properties (Theme Variables)
- All key colors (backgrounds, text, borders, cards, modals) are defined as CSS custom properties in `:root` (light theme) and `[data-theme="dark"]` (dark theme) in `index.css`.
- When the `data-theme` attribute on `<html>` changes, all components using `var(--xxx)` automatically switch colors.
- A smooth `transition: background-color 0.3s, color 0.3s` is applied for a polished toggle experience.

### DarkModeButton Component
- Follows the same pattern as `ClearChatButton` -- a Fluent UI `Button` with an icon.
- Displays a moon icon (`WeatherMoon24Regular`) in light mode and a sun icon (`WeatherSunny24Regular`) in dark mode.
- Toggles `data-theme` on `document.documentElement` and persists the choice in `localStorage`.
- Placed in the chat toolbar between "Clear Chat" and "Upload File" buttons.

### Theme Persistence
- The selected theme is stored in `localStorage` under the key `"theme"`.
- On page load, `index.tsx` reads `localStorage` and applies the saved theme immediately (before React renders) to prevent a flash of the wrong color scheme.

### Components Updated for Dark Mode
- `Chat.module.css` -- chat input background, empty state subtitle color
- `Layout.module.css` -- header background
- `Example.module.css` -- example card background, border, text color
- `Answer.module.css` -- answer bubble background, follow-up question text
- `AnalysisPanel.module.css` -- thought process panels, property pills, progress labels, subqueries table
- `HistoryItem.module.css` -- hover state, timestamps, modal background, cancel button colors

**Files:**
- `app/frontend/src/index.css` (CSS custom properties for light and dark themes)
- `app/frontend/src/index.tsx` (theme initialization on load)
- `app/frontend/src/components/DarkModeButton/DarkModeButton.tsx` (new)
- `app/frontend/src/components/DarkModeButton/DarkModeButton.module.css` (new)
- `app/frontend/src/components/DarkModeButton/index.tsx` (new)
- `app/frontend/src/pages/chat/Chat.tsx` (imports and renders `DarkModeButton`)
- `app/frontend/src/pages/chat/Chat.module.css` (uses CSS variables)
- `app/frontend/src/pages/layout/Layout.module.css` (uses CSS variables)
- `app/frontend/src/components/Example/Example.module.css` (uses CSS variables)
- `app/frontend/src/components/Answer/Answer.module.css` (uses CSS variables)
- `app/frontend/src/components/AnalysisPanel/AnalysisPanel.module.css` (uses CSS variables)
- `app/frontend/src/components/HistoryItem/HistoryItem.module.css` (uses CSS variables)
