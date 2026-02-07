# RAG Chat App – Setup Guide (Cloud Ingestion + Auth)

This project is the [Azure-Samples/azure-search-openai-demo](https://github.com/Azure-Samples/azure-search-openai-demo) RAG chat app, configured for **cloud ingestion** and with notes for **Gmail + Microsoft account** login.

---

## Prerequisites (already checked)

- **Azure Developer CLI (azd)** – [Install](https://learn.microsoft.com/azure/developer/azure-developer-cli/install-azd)
- **Python** 3.10–3.14 (for local backend: 3.11 or 3.12 recommended if `pip install` fails on Windows; see below)
- **Node.js** 20+
- **Git**
- **PowerShell 7+** (Windows)

### `azd provision` / `azd up` fails: "'C:\Users\Ivan' is not recognized..."

This usually happens when your **Windows username has a space** (e.g. "Ivan Gahiire"). The Bicep build step receives an unquoted path and fails.

**Recommended: use the wrapper script (no path changes needed)**

From the project root in PowerShell:

```powershell
.\scripts\azd-up-no-spaces.ps1
```

This sets `USERPROFILE` to the 8.3 short path (e.g. `C:\Users\IVANGA~1`) for that run only, then runs `azd up`. Your real profile is unchanged.

**Other workarounds:**

1. **Run from a folder without spaces**  
   Clone or copy the project to a path with no spaces (e.g. `D:\ragapp`) and run `azd up` from there.

2. **Set short path manually**  
   In a new PowerShell window, run:
   ```powershell
   (New-Object -ComObject Scripting.FileSystemObject).GetFolder("$env:USERPROFILE").ShortPath
   ```
   Then set `USERPROFILE` to the returned path (e.g. `$env:USERPROFILE = "C:\Users\IVANGA~1"`) and run `azd up`. (Revert `USERPROFILE` afterward.)

3. **Update Azure CLI and azd**  
   Install the latest [Azure CLI](https://learn.microsoft.com/cli/azure/install-azure-cli-windows) and run `winget upgrade Microsoft.Azd`, then try again.

### Backend install on Windows

If `pip install -r app/backend/requirements.txt` fails with a **Rust/linker** error (e.g. `cannot open file 'msvcrt.lib'`) when building the `jiter` package:

- Use **Python 3.11 or 3.12** in a virtual environment for the backend (pre-built wheels are more likely available), or
- Install **Visual Studio Build Tools** with the “Desktop development with C++” workload and ensure the environment can find `msvcrt.lib` (Windows SDK).

The frontend (`npm install` in `app/frontend`) is already installed.

### Local run: `CredentialUnavailableError` / `ClientAuthenticationError`

When you run the app locally, it needs to authenticate to Azure OpenAI and Azure AI Search. Use one of these:

**Option A – Sign in with Azure (recommended)**

1. Open a terminal (PowerShell or Command Prompt).
2. Run **`az login`** (or **`azd auth login`**). A browser will open to sign in.
3. From the **same terminal**, start the backend (e.g. `.\app\start.ps1` or the Quart command). Do not start the backend from a different window or from the IDE’s “run” if that uses a different environment.
4. Open http://localhost:50505 and try chat again.

**Option B – Use API keys (no browser login)**

1. In Azure Portal, get:
   - **Azure AI Search** → your search service → **Keys** → copy an **Admin key**.
   - **Azure OpenAI** → your OpenAI resource → **Keys and Endpoint** → copy a **key**.
2. Set them in your azd environment (so they load with `azd env get-values`):
   ```powershell
   azd env set AZURE_SEARCH_API_KEY "<paste-search-admin-key>"
   azd env set AZURE_OPENAI_API_KEY_OVERRIDE "<paste-openai-key>"
   ```
3. Restart the backend (e.g. run `.\app\start.ps1` again). The app will use these keys for Search and OpenAI and won’t need `az login`.

---

## 1. Cloud ingestion (enabled)

Cloud ingestion is **already enabled** in this repo:

- **`azure.yaml`** – The three Azure Functions (document-extractor, figure-processor, text-processor) are uncommented so they deploy with `azd up`.
- Data is ingested from **Azure Blob Storage** via an Azure AI Search indexer that calls these functions.

### Before first deploy: set environment variables

Run these **before** `azd up` (use a new index name when using cloud ingestion):

```powershell
azd env set AZURE_SEARCH_INDEX cloudindex
azd env set USE_CLOUD_INGESTION true
```

Optional: increase embedding capacity to reduce rate limits during large ingestion:

```powershell
azd env set AZURE_OPENAI_EMB_DEPLOYMENT_CAPACITY 400
```

### Using your existing Blob container (48GB of Word/PDF)

Your documents are already in **one Azure Blob Storage container**. To use that storage instead of the one created by the template:

1. **Use your existing storage account and resource group** (see [Deploy with existing resources](docs/deploy_existing.md#azure-storage-account)):

   ```powershell
   azd env set AZURE_STORAGE_ACCOUNT <your-storage-account-name>
   azd env set AZURE_STORAGE_RESOURCE_GROUP <resource-group-containing-the-storage-account>
   ```

2. **Container name**: The template defaults to container name `content`. If your 48GB is in a different container, set it **after** the first deploy by configuring the indexer’s data source to use that container (see `app/backend/setup_cloud_ingestion.py` and the indexer creation; the container is from `AZURE_STORAGE_CONTAINER`, which may be set in infra/main.parameters.json or env). You can also set the container via parameters if the Bicep exposes it.

3. **First run**: If you use existing storage, run `azd up` once to provision everything. The **postdeploy** step runs `scripts/setup_cloud_ingestion.ps1`, which creates the indexer and skillset and can upload an initial set of files. For 48GB, the indexer will process blobs in the container over time; you can run or schedule the indexer from the Azure Portal.

4. **New index**: Cloud ingestion uses a different index schema (e.g. `parent_id`). Do not use an index that was created with local/prepdocs only; use a fresh index (e.g. `cloudindex` as above).

See [Data ingestion](docs/data_ingestion.md) and [Cloud ingestion](docs/data_ingestion.md#cloud-ingestion) for full details.

---

## 2. Authentication and chat history

For **Entra ID login** and **Cosmos DB chat history** (app registrations, env vars, local dev), see **[AUTH_AND_CHAT_HISTORY_SETUP.md](AUTH_AND_CHAT_HISTORY_SETUP.md)**.

### Gmail + Microsoft accounts (optional)

The sample’s **built-in** auth is **Microsoft Entra ID only** (see [Login and ACL](docs/login_and_acl.md)). It does **not** support Gmail or “personal Microsoft accounts” out of the box.

To support **Gmail** and **optional Microsoft (personal or work)** login, you have two main options:

### Option A – Add a separate identity provider (recommended)

- Use an identity provider that supports **Google** and **Microsoft** (e.g. **Firebase Authentication**, **Auth0**, **Azure AD B2C** with Google + Microsoft identity providers).
- Your clients (web app, React Native, Word add-in) sign in with Google or Microsoft via that provider and receive a **JWT** (or session token).
- Your **backend** stays unchanged as an HTTP/JSON API; you add a middleware or reverse-proxy layer that:
  - Validates the JWT (e.g. Firebase ID token or Auth0 token).
  - Optionally maps the user to an internal user id and, if you use document-level access control later, to Azure AI Search security filters (e.g. by mapping to Entra object IDs if you sync identities, or by your own ACL model).

No Azure login details need to be shared; you configure the provider in your own tenant/project.

### Option B – Microsoft Entra only (sample default)

- Keep **Microsoft Entra** as the only login. Users sign in with **work or school** Microsoft accounts (or personal Microsoft accounts if your Entra tenant allows guest users).
- **Gmail** would not be supported unless you add a second provider (Option A).

For **Gmail + optional Microsoft**, plan on implementing **Option A** (e.g. Firebase Auth or Auth0) and then wiring the issued tokens into your backend in a later phase.

---

## 3. Deploy and run

1. **Login to Azure** (you run this locally; no need to share credentials):

   ```powershell
   azd auth login
   ```

2. **Create environment** (if not already created):

   ```powershell
   azd env new
   ```

3. **Set cloud ingestion and index name** (if not already set):

   ```powershell
   azd env set AZURE_SEARCH_INDEX cloudindex
   azd env set USE_CLOUD_INGESTION true
   ```

4. **Optional – use existing storage** (where your 48GB lives):

   ```powershell
   azd env set AZURE_STORAGE_ACCOUNT <your-storage-account-name>
   azd env set AZURE_STORAGE_RESOURCE_GROUP <your-storage-resource-group>
   ```

5. **Provision and deploy**:

   ```powershell
   azd up
   ```

6. **Run locally** (after a successful `azd up`):

   ```powershell
   .\app\start.ps1
   ```

   Then open http://127.0.0.1:50505 .

---

## 4. Summary

| Item                    | Status / action                                                |
|-------------------------|----------------------------------------------------------------|
| Repo cloned             | Done                                                            |
| Cloud ingestion         | Enabled in `azure.yaml`                                         |
| Index name              | Set `AZURE_SEARCH_INDEX=cloudindex` before first `azd up`      |
| Existing Blob (48GB)    | Set `AZURE_STORAGE_ACCOUNT` and `AZURE_STORAGE_RESOURCE_GROUP` |
| Gmail + Microsoft login  | Add Firebase Auth / Auth0 / Azure B2C and validate tokens in backend |

For more detail, see the repo’s [README](README.md), [Data ingestion](docs/data_ingestion.md), [Customization](docs/customization.md), and [Login and ACL](docs/login_and_acl.md).
