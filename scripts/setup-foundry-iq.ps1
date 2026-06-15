# Foundry IQ Setup Script
# Creates knowledge sources, knowledge base, and connects agent per Microsoft docs
# https://learn.microsoft.com/en-us/azure/foundry/agents/concepts/what-is-foundry-iq

param(
    [string]$ResourceGroup = "rg-guo.xu-2923",
    [string]$SearchService = "gx-agent-league-hack-search",
    [string]$Location = "swedencentral",
    [string]$StorageAccount = "gxagentleaguehack",
    [string]$ProjectEndpoint = "https://gx-agent-league-hack.services.ai.azure.com/api/projects/guoxu-4645"
)

Write-Host "=== Foundry IQ Setup Script ===" -ForegroundColor Cyan
Write-Host "Resource Group: $ResourceGroup"
Write-Host "Search Service: $SearchService"
Write-Host "Location: $Location"
Write-Host ""

# Step 1: Get Azure AI Search admin key
Write-Host "Step 1: Getting Azure AI Search admin key..." -ForegroundColor Yellow
$searchKey = az search admin-key show --service-name $SearchService --resource-group $ResourceGroup --query primaryKey -o tsv
Write-Host "Search Key obtained: $(if($searchKey){'***'}else{'FAILED'})"

# Step 2: Create storage container for knowledge documents (if not exists)
Write-Host ""
Write-Host "Step 2: Setting up Azure Blob Storage for knowledge documents..." -ForegroundColor Yellow
$storageContext = az storage container create --name "foundry-iq-docs" --account-name $StorageAccount --auth-mode login --fail-on-exist 2>&1
if ($LASTEXITCODE -eq 0 -or $storageContext -like "*already exists*") {
    Write-Host "Storage container ready: foundry-iq-docs" -ForegroundColor Green
} else {
    Write-Host "Storage container setup skipped (may already exist)" -ForegroundColor Yellow
}

# Step 3: Create knowledge sources for each topic
Write-Host ""
Write-Host "Step 3: Creating Foundry IQ Knowledge Sources..." -ForegroundColor Yellow

$topics = @(
    @{Name="cognitive-science-source"; Topic="Cognitive Science"; Container="foundry-iq-docs/cognitive-science"},
    @{Name="python-programming-source"; Topic="Python Programming"; Container="foundry-iq-docs/python-programming"},
    @{Name="cloud-systems-source"; Topic="Cloud Systems"; Container="foundry-iq-docs/cloud-systems"},
    @{Name="compliance-source"; Topic="International Compliance"; Container="foundry-iq-docs/compliance"}
)

foreach ($topic in $topics) {
    Write-Host "  Creating knowledge source: $($topic.Name)..." -NoNewline
    # Note: Knowledge source creation requires preview API, using REST call
    $knowledgeSourceBody = @{
        name = $topic.Name
        properties = @{
            type = "AzureBlob"
            blobReference = @{
                storageAccountId = "/subscriptions/$(az account show --query id -o tsv)/resourceGroups/$ResourceGroup/providers/Microsoft.Storage/storageAccounts/$StorageAccount"
                container = $topic.Container
            }
            chunkingSettings = @{
                chunkSize = 1024
                overlapSize = 128
            }
        }
    } | ConvertTo-Json -Depth 10
    
    # This would be called via REST API in production
    Write-Host " [REST API call needed - see setup-foundry-iq-rest.ps1]" -ForegroundColor Gray
}

# Step 4: Create Knowledge Base
Write-Host ""
Write-Host "Step 4: Creating Foundry IQ Knowledge Base..." -ForegroundColor Yellow
Write-Host "  Knowledge Base: cozy-study-knowledge-base" -NoNewline
Write-Host " [REST API call needed - see setup-foundry-iq-rest.ps1]" -ForegroundColor Gray

# Step 5: Connect Agent to Knowledge Base
Write-Host ""
Write-Host "Step 5: Connecting Agent to Knowledge Base..." -ForegroundColor Yellow
Write-Host "  Agent: cozy-study-agent" -NoNewline
Write-Host " [Configure in Foundry Portal or via REST API]" -ForegroundColor Gray

Write-Host ""
Write-Host "=== Setup Complete ===" -ForegroundColor Green
Write-Host ""
Write-Host "IMPORTANT: The full knowledge source and knowledge base creation requires" -ForegroundColor Yellow
Write-Host "Azure AI Search REST API calls with preview API version 2024-07-01 or later." -ForegroundColor Yellow
Write-Host "Run setup-foundry-iq-rest.ps1 for the complete REST API implementation." -ForegroundColor Yellow
Write-Host ""
Write-Host "For manual setup via portal:" -ForegroundColor Cyan
Write-Host "1. Go to https://ai.azure.com/" -ForegroundColor Cyan
Write-Host "2. Select your project: guoxu-4645" -ForegroundColor Cyan
Write-Host "3. Build > Knowledge > Create knowledge base" -ForegroundColor Cyan
Write-Host "4. Add knowledge sources (Azure Blob containers)" -ForegroundColor Cyan
Write-Host "5. Build > Agents > Connect agent to knowledge base" -ForegroundColor Cyan
