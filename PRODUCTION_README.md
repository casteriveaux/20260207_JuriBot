# JuriBot AI Legal Assistant — Production Deployment Guide

## Table of Contents

1. [Architecture Overview](#architecture-overview)
2. [Azure Infrastructure (Already Provisioned)](#azure-infrastructure-already-provisioned)
3. [Development vs Production Configuration](#development-vs-production-configuration)
4. [Deployment Process](#deployment-process)
5. [Authentication Setup](#authentication-setup)
6. [Chat History](#chat-history)
7. [System Prompt Configuration](#system-prompt-configuration)
8. [Feature Flags Reference](#feature-flags-reference)
9. [Freemium Model](#freemium-model)
10. [Payment Integration](#payment-integration)
11. [Scaling & Cost Estimates](#scaling--cost-estimates)
12. [Custom Domain](#custom-domain)
13. [Future Roadmap](#future-roadmap)

---

## Architecture Overview

This is an Azure-native cloud app, **not** a traditional cPanel/shared hosting website. The backend is Python (Quart/ASGI), which requires a container-based or PaaS deployment.

```
Users (browsers / mobile apps)
        |
   [Custom Domain]  e.g. juribot.ai or juribot.ug
        |
   [Azure Front Door / CDN]  — global edge caching for static assets
        |
   [Azure Container Apps]  — runs the backend (auto-scales 1-N instances)
        |
   ┌────┼──────────────────────────────────┐
   |    |                |                  |
[Azure AI Search]  [Azure OpenAI]  [Azure Blob Storage (48GB docs)]
   |
[Azure CosmosDB]  — chat history + user prompt counters
   |
[Azure Entra ID]  — authentication (Google, Microsoft accounts)
   |
[Payment Gateway]  — MTN MoMo, Pesapal, or Flutterwave
```

**Why not cPanel/shared hosting?**
- cPanel is designed for PHP/WordPress-style sites
- This app needs persistent Python processes, WebSocket support, and low-latency access to Azure AI services
- Azure Container Apps provides auto-scaling, managed SSL, and built-in monitoring

---

## Azure Infrastructure (Already Provisioned)

Running `azd up` with environment `juribot-environment-local` provisioned these resources in the `rg-juribot-environment-local` resource group (East US):

| Resource | Type | Purpose | Status |
|---|---|---|---|
| Azure Container Apps | Compute | Hosts the web app (auto-scales) | Provisioned |
| Azure AI Search | Search | Indexes & searches 23K+ legal documents | Provisioned, indexer running |
| Azure OpenAI | AI | Powers chat responses & embeddings | Provisioned |
| Azure Blob Storage (`st3heacg6htcb2i`) | Storage | Stores 48GB of legal documents | Provisioned, documents uploaded |
| Azure Container Registry | Registry | Stores Docker images of the app | Provisioned |
| Azure Functions | Compute | Document extraction, figure/text processing (cloud ingestion) | Provisioned |
| CosmosDB | Database | Chat history (per-user) | Needs enabling |
| Entra ID App Registration | Auth | User authentication | Needs configuration |

---

## Development vs Production Configuration

The app uses **one codebase, two deployments** controlled by environment variables. No separate codebases needed.

### Development Deployment (current)
- Developer settings gear wheel: **visible**
- Thought Process / Supporting Content tabs: **visible**
- Authentication: **disabled** (open access)
- Chat history: **disabled**
- System prompt: **editable** via developer settings UI

### Production Deployment
- Developer settings gear wheel: **hidden**
- Thought Process / Supporting Content tabs: **hidden**
- Authentication: **enabled** (Google + Microsoft accounts)
- Chat history: **enabled** (CosmosDB, per-user)
- System prompt: **fixed** (configured server-side)
- Freemium counter: **enabled**

### Key Environment Variables for Production

```bash
# Authentication
AZURE_USE_AUTHENTICATION=true
AZURE_SERVER_APP_ID=<server-app-id>
AZURE_SERVER_APP_SECRET=<server-app-secret>
AZURE_CLIENT_APP_ID=<client-app-id>
AZURE_AUTH_TENANT_ID=<tenant-id>

# Chat History (CosmosDB)
USE_CHAT_HISTORY_COSMOS=true
AZURE_COSMOSDB_ACCOUNT=<cosmos-account-name>

# UI Feature Flags (production hides dev tools)
SHOW_DEVELOPER_SETTINGS=false          # needs to be added
SHOW_ANALYSIS_TABS=false               # needs to be added

# Chat History (browser-based alternative, no Azure dependency)
USE_CHAT_HISTORY_BROWSER=true
```

---

## Deployment Process

### Step 1 — Local Development (current stage)
- Run locally with `.\app\start.ps1`
- Test chat, customize UI, tune system prompt
- Wait for indexer to finish processing all documents

### Step 2 — Configure Production Features
- Enable authentication via Entra ID
- Enable CosmosDB chat history
- Set feature flags to hide developer tools
- Lock in the system prompt

### Step 3 — Deploy to Azure
```powershell
# From the project root:
azd up --environment juribot-production
```
This single command:
1. Builds a Docker container from the app
2. Pushes it to Azure Container Registry
3. Deploys to Azure Container Apps
4. Takes ~10-15 minutes

### Step 4 — Add Custom Domain
1. Purchase a domain (e.g. `juribot.ai`, `juribot.ug`, `juribot.com`)
2. In Azure Portal → Container Apps → Custom Domains
3. Add a CNAME record pointing to the Container Apps URL
4. Azure auto-provisions a free SSL certificate (HTTPS)

### Step 5 — Go Live
- Users visit `https://juribot.ai`
- Sign in with Google or Microsoft accounts
- Chat with the AI legal assistant
- Chat history saved per user

---

## Authentication Setup

The app uses **Azure Entra ID** (formerly Azure AD) with external identity providers.

### Supported Login Methods
- **Microsoft accounts** (personal + work): native Entra ID support
- **Google (Gmail) accounts**: configured as an external identity provider in Entra ID

### Setup Steps
1. Register a **Server App** in Entra ID (for the backend API)
2. Register a **Client App** in Entra ID (for the frontend SPA)
3. Add Google as an external identity provider
4. Set the environment variables listed above
5. Redeploy with `azd up`

### Relevant Files
- `app/frontend/src/authConfig.ts` — frontend auth configuration
- `app/backend/core/authentication.py` — backend auth helper
- `app/backend/app.py` — auth decorators on routes

---

## Chat History

### Two Built-in Providers

1. **CosmosDB (recommended for production)**
   - Cloud storage, persists across devices
   - User isolation (each user sees only their history)
   - Enable: `USE_CHAT_HISTORY_COSMOS=true`
   - Requires CosmosDB account provisioned

2. **Browser (IndexedDB)**
   - Local to the browser, no cloud dependency
   - Good for development/testing
   - Enable: `USE_CHAT_HISTORY_BROWSER=true`

### Chat History Features (already built)
- Session list grouped by date (Today, Yesterday, Last 7 days, Last 30 days)
- Infinite scroll
- Delete individual sessions
- Resume previous conversations

### Relevant Files
- `app/backend/chat_history/cosmosdb.py` — CosmosDB provider
- `app/frontend/src/components/HistoryProviders/` — frontend providers
- `app/frontend/src/components/HistoryPanel/` — history UI

---

## System Prompt Configuration

### Default Prompt Location
`app/backend/approaches/prompts/chat_answer_question.prompty`

### How to Customize
1. **Via Developer Settings UI** — use the "Override prompt template" text field
   - Enter text to replace the entire prompt
   - Prefix with `>>>` to inject into the existing prompt
2. **Via the `.prompty` file** — edit the default prompt directly for production

### Recommended Production Prompt (Legal Assistant)
```
You are JuriBot, an AI legal research assistant specializing in Ugandan law.
You help legal professionals, law students, and the general public understand
court decisions, legal precedents, and statutory provisions based on the
indexed legal documents.

Be precise and cite specific cases, statutes, and page numbers.
When a question falls outside the indexed documents, clearly state that
you don't have sufficient information rather than speculating.
Always provide the case citation in standard legal format.
Do not provide legal advice — clarify that your responses are for
informational and research purposes only.
```

### Relevant Files
- `app/backend/approaches/approach.py` (lines 910-917) — prompt override logic
- `app/backend/approaches/chatreadretrieveread.py` — prompt rendering

---

## Feature Flags Reference

All flags are set via environment variables in the backend and served to the frontend via `GET /config`.

| Environment Variable | Default | Description |
|---|---|---|
| `USE_CHAT_HISTORY_BROWSER` | false | Enable browser-local chat history |
| `USE_CHAT_HISTORY_COSMOS` | false | Enable CosmosDB cloud chat history |
| `AZURE_USE_AUTHENTICATION` | false | Enable user authentication |
| `AZURE_ENABLE_UNAUTHENTICATED_ACCESS` | false | Allow unauthenticated users |
| `AZURE_ENFORCE_ACCESS_CONTROL` | false | Per-document access control |
| `USE_MULTIMODAL` | false | Enable image/multimodal features |
| `USE_VECTORS` | true | Enable vector search |
| `USE_USER_UPLOAD` | false | Allow users to upload documents |
| `ENABLE_LANGUAGE_PICKER` | false | Show language selector |
| `USE_SPEECH_INPUT_BROWSER` | false | Enable voice input |
| `USE_SPEECH_OUTPUT_BROWSER` | false | Enable text-to-speech (browser) |
| `USE_SPEECH_OUTPUT_AZURE` | false | Enable text-to-speech (Azure) |

### Flags to Add (for production UI)
These need to be implemented:
- `SHOW_DEVELOPER_SETTINGS` — show/hide the gear wheel
- `SHOW_ANALYSIS_TABS` — show/hide Thought Process & Supporting Content tabs

---

## Freemium Model

### Design
- **Free tier**: 50 prompts per user account
- **Paid tier**: unlimited prompts (subscription or pay-per-use)
- **Prompt counter**: visible in the chat UI showing remaining free prompts

### Implementation Plan

1. **Prompt Counter Storage** (CosmosDB)
   - Add a `prompt_count` field to the user's CosmosDB document
   - Increment on each `POST /chat/stream` request
   - Return remaining count in the response headers or a separate endpoint

2. **Frontend Counter Display**
   - Show a badge/counter near the chat input: "47 of 50 free prompts remaining"
   - When exhausted, show a paywall: "Upgrade to continue chatting"

3. **Backend Enforcement**
   - Check `prompt_count` before processing chat requests
   - Return HTTP 402 (Payment Required) when limit exceeded
   - Bypass limit for paid users (check payment status)

4. **Payment Verification**
   - After successful payment, update user record in CosmosDB
   - Set `subscription_status: "paid"` or `paid_until: <date>`

---

## Payment Integration

### Option 1: MTN MoMo API (Mobile Money) — Recommended for Uganda
- **Website**: https://momodeveloper.mtn.com/api-documentation
- **How it works**: Request-to-pay flow — you send a payment request to the user's phone, they confirm with their PIN
- **Python libraries**:
  - `momoapi-python` — https://github.com/sparkplug/momoapi-python
  - `pytekmomoapi` — https://pytekmomoapi.readthedocs.io/
  - `momogateway` (PyPI) — https://github.com/jonahgeek/python-mtn-momo-gateway
- **Setup**:
  1. Sign up at https://momodeveloper.mtn.com
  2. Subscribe to the **Collections** product
  3. Get Primary and Secondary subscription keys
  4. Test in Sandbox, then go live
- **Currencies**: UGX (Uganda Shillings)

### Option 2: Pesapal — Multi-method payment gateway for East Africa
- **Website**: https://www.pesapal.com/ug/business/online
- **Supports**: MTN MoMo, Airtel Money, Visa, Mastercard, bank transfers
- **API Docs**: https://www.pesapal.com/ug/business/online/api-plugins
- **Why consider**: Single integration for mobile money + cards + bank transfers
- **Currencies**: UGX, USD

### Option 3: Flutterwave — Pan-African payment gateway
- **Website**: https://flutterwave.com
- **Supports**: Mobile money (MTN, Airtel), cards, bank transfers, USSD
- **Coverage**: 150+ currencies, works across Africa
- **Python SDK**: Available

### Option 4: Relworx Payments — Uganda-focused
- **Website**: https://payments.relworx.com/docs
- **Supports**: MTN MoMo, Airtel Money, Visa
- **Range**: UGX 500 to UGX 5,000,000 per transaction
- **API**: Developer-friendly REST API

### Stripe Status in Uganda
Stripe supports **tax calculation** in Uganda but general payment processing for Ugandan merchants is **not confirmed** as of early 2026. Check https://stripe.com/global for the latest availability. Even if available, Stripe does not natively support MTN MoMo, so you'd still need a local gateway for mobile money.

### Decision
**Starting with MTN MoMo API** (developer account already active). This covers the dominant payment method in Uganda. Bank transfer and card payments via Pesapal or Flutterwave can be added later as a second payment option.

---

## Scaling & Cost Estimates

### Expected Usage
- Total users: ~2,000
- Concurrent users: ~200
- Average prompts per user per day: ~10-20

### Azure Container Apps Scaling
- **Min instances**: 1 (always on)
- **Max instances**: 10 (auto-scales based on HTTP traffic)
- **Scale trigger**: concurrent requests per instance

### Estimated Monthly Costs (East US region)

| Resource | Estimate | Notes |
|---|---|---|
| Azure Container Apps | $30-80/mo | 1-3 instances average |
| Azure OpenAI (GPT-4o) | $100-300/mo | Biggest variable cost; depends on prompt volume |
| Azure AI Search (Standard) | $250/mo | Fixed cost for the index |
| Azure Blob Storage | $5-10/mo | 48GB stored |
| CosmosDB | $25-50/mo | Chat history storage |
| Azure Container Registry | $5/mo | Docker image storage |
| Custom Domain + SSL | Free | Included with Container Apps |
| **Total estimate** | **$415-695/mo** | Scales with usage |

### The Bottleneck: Azure OpenAI
- Each chat response uses ~1,000-4,000 tokens
- Default quota: 80K-120K tokens per minute (varies by model)
- With 200 concurrent users, you may need to **request a quota increase** from Azure
- Consider using GPT-4o-mini for cheaper responses where full GPT-4o isn't needed

---

## Custom Domain

### Steps
1. **Buy a domain** from any registrar (Namecheap, GoDaddy, Google Domains, etc.)
2. **In Azure Portal** → Container Apps Environment → Custom Domains
3. **Add DNS records**:
   - CNAME: `www` → `<your-container-app>.azurecontainerapps.io`
   - A record: `@` → Container Apps IP (for apex domain)
4. **Azure provisions SSL automatically** (free managed certificate)
5. **Force HTTPS** redirect in the app settings

---

## Future Roadmap

### Phase 1 — MVP Production Web App (current focus)
- [x] Core RAG chat functionality
- [x] 48GB legal document ingestion
- [x] Citation display with PDF viewer
- [x] Custom UI text (JuriBot branding)
- [ ] Enable authentication (Google + Microsoft)
- [ ] Enable CosmosDB chat history
- [ ] Hide developer tools in production
- [ ] System prompt for legal assistant persona
- [ ] Deploy to Azure with custom domain

### Phase 2 — Freemium & Payments
- [ ] Prompt counter (50 free prompts)
- [ ] Payment integration (MTN MoMo + Pesapal)
- [ ] Subscription management (paid/free user states)
- [ ] Payment confirmation and receipt

### Phase 3 — MS Word Plugin
- [ ] Office Add-in that calls the same backend API
- [ ] Select text in Word → ask JuriBot about it
- [ ] Insert citations directly into documents

### Phase 4 — React Native Mobile App
- [ ] Cross-platform mobile app (iOS + Android)
- [ ] Same backend API, mobile-optimized UI
- [ ] Push notifications for responses
- [ ] Offline chat history sync

---

## Key Files Reference

| File | Purpose |
|---|---|
| `app/backend/app.py` | Main backend, routes, config, auth setup |
| `app/backend/approaches/prompts/chat_answer_question.prompty` | Default system prompt |
| `app/backend/approaches/chatreadretrieveread.py` | Core RAG chat logic |
| `app/backend/core/authentication.py` | Authentication helper |
| `app/backend/chat_history/cosmosdb.py` | CosmosDB chat history |
| `app/frontend/src/pages/chat/Chat.tsx` | Main chat page UI |
| `app/frontend/src/components/Settings/Settings.tsx` | Developer settings panel |
| `app/frontend/src/components/AnalysisPanel/AnalysisPanel.tsx` | Citation/thought process panel |
| `app/frontend/src/components/Answer/AnswerParser.tsx` | Citation parsing (modified for nested brackets) |
| `app/frontend/src/locales/en/translation.json` | UI text strings |
| `app/frontend/src/authConfig.ts` | Frontend auth config |
| `azure.yaml` | Azure Developer CLI service definitions |
| `infra/main.bicep` | Azure infrastructure-as-code |
| `scripts/flatten_blobs.py` | Utility: flatten blob storage structure |
| `scripts/rename_semicolons.py` | Utility: rename blobs with semicolons |
| `scripts/get_indexer_status.py` | Utility: monitor Azure AI Search indexer |
| `SETUP.md` | Local development setup guide |
