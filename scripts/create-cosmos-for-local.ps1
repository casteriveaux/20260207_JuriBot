# Create a Cosmos DB account, database, and chat-history container for local testing.
# The container uses composite partition key (entra_oid, session_id) as required by the app.
# Run from repo root. Requires: Azure CLI, logged in (az login).
#
# Usage:
#   .\scripts\create-cosmos-for-local.ps1
#   .\scripts\create-cosmos-for-local.ps1 -ResourceGroup rg-juribot-environment-local -Location eastus -AccountName mycosmoslocal
#   .\scripts\create-cosmos-for-local.ps1 -UseFreeTier   # one free Cosmos account per subscription
#
# Then set in .env.auth.local:
#   USE_CHAT_HISTORY_COSMOS=true
#   AZURE_COSMOSDB_ACCOUNT=<AccountName>
#   AZURE_CHAT_HISTORY_DATABASE=chat-database
#   AZURE_CHAT_HISTORY_CONTAINER=chat-history-v2

param(
    [string] $ResourceGroup = "rg-juribot-environment-local",
    [string] $Location = "eastus",
    [string] $AccountName = "",
    [switch] $UseFreeTier
)

$ErrorActionPreference = "Stop"
$scriptDir = $PSScriptRoot
$repoRoot = Split-Path -Parent (Split-Path -Parent $scriptDir)
if (-not (Test-Path (Join-Path $repoRoot "app"))) { $repoRoot = $scriptDir }

$DatabaseName = "chat-database"
$ContainerName = "chat-history-v2"

$account = az account show 2>$null | ConvertFrom-Json
if (-not $account) {
    Write-Host "Run 'az login' first."
    exit 1
}

$rg = az group show --name $ResourceGroup 2>$null | ConvertFrom-Json
if (-not $rg) {
    Write-Host "Resource group '$ResourceGroup' does not exist. Create it first or pass -ResourceGroup with an existing group."
    exit 1
}
$Location = $rg.location
Write-Host "Using resource group: $ResourceGroup (location: $Location)"

if ([string]::IsNullOrWhiteSpace($AccountName)) {
    $suffix = -join ((48..57) + (97..122) | Get-Random -Count 6 | ForEach-Object { [char]$_ })
    $AccountName = "cosmos-chat-local-$suffix"
    $AccountName = $AccountName.ToLower()
}
Write-Host "Cosmos DB account name: $AccountName"

$createArgs = @(
    "cosmosdb", "create",
    "--name", $AccountName,
    "--resource-group", $ResourceGroup,
    "--locations", "regionName=$Location",
    "--default-consistency-level", "Session",
    "--output", "none"
)
if ($UseFreeTier) {
    $createArgs += "--enable-free-tier"
} else {
    $createArgs += "--capabilities", "EnableServerless"
}
Write-Host "Creating Cosmos DB account (this may take a few minutes)..."
& az @createArgs
if ($LASTEXITCODE -ne 0) {
    if ($UseFreeTier) {
        Write-Host "Free tier failed (only one free account per subscription?). Try without -UseFreeTier."
    }
    exit $LASTEXITCODE
}

Write-Host "Creating SQL database: $DatabaseName"
az cosmosdb sql database create `
    --account-name $AccountName `
    --resource-group $ResourceGroup `
    --name $DatabaseName `
    --output none 2>$null
if ($LASTEXITCODE -ne 0) {
    Write-Host "Database create returned $LASTEXITCODE (may already exist)."
}

$bicepPath = Join-Path $scriptDir "cosmos-chat-history-container.bicep"
if (-not (Test-Path $bicepPath)) {
    Write-Host "Bicep not found: $bicepPath"
    exit 1
}

$throughputParam = if ($UseFreeTier) { 400 } else { 0 }
Write-Host "Deploying container $ContainerName (composite partition key)..."
az deployment group create `
    --resource-group $ResourceGroup `
    --template-file $bicepPath `
    --parameters cosmosAccountName=$AccountName databaseName=$DatabaseName containerName=$ContainerName throughput=$throughputParam `
    --output none
if ($LASTEXITCODE -ne 0) {
    exit $LASTEXITCODE
}

Write-Host ""
Write-Host "Done. Add to .env.auth.local:"
Write-Host "  USE_CHAT_HISTORY_COSMOS=true"
Write-Host "  AZURE_COSMOSDB_ACCOUNT=$AccountName"
Write-Host "  AZURE_CHAT_HISTORY_DATABASE=$DatabaseName"
Write-Host "  AZURE_CHAT_HISTORY_CONTAINER=$ContainerName"
Write-Host ""
Write-Host "Backend uses DefaultAzureCredential (az login). Assign your user 'Cosmos DB Data Contributor' on the account or resource group, e.g.:"
Write-Host "  az cosmosdb sql role assignment create --account-name $AccountName --resource-group $ResourceGroup --scope \"/\" --principal-id \$(az ad signed-in-user show --query id -o tsv) --role-definition-id 00000000-0000-0000-0000-000000000002"
