# GitHub authentication for push/pull

Your Git is already set to use **Git Credential Manager** (`credential.helper=manager`). Use one of the options below so `git push` and `git pull` can access GitHub.

---

## Option 1: Browser sign-in (recommended)

1. In a terminal, run:
   ```powershell
   cd "d:\Software Builds\RAG Python AI Chat App"
   git push -u origin main
   ```
2. When prompted, choose **Sign in with your browser** (or **GitHub**).
3. Complete sign-in in the browser and authorize Git Credential Manager.
4. After that, pushes and pulls to GitHub will use the stored credential.

---

## Option 2: Personal access token (PAT)

If the browser flow fails or you prefer a token:

1. On GitHub: **Settings** → **Developer settings** → **Personal access tokens** → **Tokens (classic)**.
2. **Generate new token (classic)**. Name it e.g. `JuriBot backup`. Scopes: **repo** (full control).
3. Copy the token (you won’t see it again).
4. When you run `git push`, use:
   - **Username**: your GitHub username (e.g. `casteriveaux`)
   - **Password**: paste the token (not your GitHub password).

Git Credential Manager will store it so you don’t have to enter it every time.

---

## Option 3: GitHub CLI

```powershell
winget install GitHub.cli
gh auth login
```

Follow the prompts (browser or token). After that, `git push` will use the same credentials.

---

## Repo and remote

- **Repo**: https://github.com/casteriveaux/20260207_JuriBot  
- **origin**: points to the repo above  
- **upstream**: points to the original Azure Samples repo (for reference only)

After auth is set up, run:

```powershell
git push -u origin main
```

If the push fails with **remote unpack failed** (index-pack failed), the repo history from the original Azure Samples repo is very large and GitHub may reject it. In that case we can push a **single-commit backup** (no history) so your current code is still saved. Ask to "push JuriBot as a single commit to GitHub" and we’ll do that.
