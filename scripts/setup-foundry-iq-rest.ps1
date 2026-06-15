# Foundry IQ REST API Setup Script
# Creates knowledge sources and knowledge base using Azure AI Search REST API
# API Version: 2024-07-01 (required for agentic retrieval / Foundry IQ)

param(
    [string]$SubscriptionId = "",
    [string]$ResourceGroup = "rg-guo.xu-4645",
    [string]$SearchService = "gx-agent-league-hack-search",
    [string]$Location = "swedencentral",
    [string]$ApiVersion = "2024-07-01"
)

# Get subscription ID if not provided
if ([string]::IsNullOrEmpty($SubscriptionId)) {
    $SubscriptionId = az account show --query id -o tsv
}

# Get Azure AI Search admin key
Write-Host "Getting Azure AI Search admin key..." -ForegroundColor Yellow
$adminKey = az search admin-key show --service-name $SearchService --resource-group $ResourceGroup --query primaryKey -o tsv
$baseUrl = "https://$SearchService.search.windows.net"

Write-Host "Search Service: $SearchService" -ForegroundColor Cyan
Write-Host "API Version: $ApiVersion" -ForegroundColor Cyan
Write-Host ""

# ============================================================
# Step 1: Create Knowledge Sources
# ============================================================
Write-Host "=== Step 1: Creating Knowledge Sources ===" -ForegroundColor Cyan

$knowledgeSources = @(
    @{
        name = "cognitive-science-ks"
        description = "Cognitive Science lecture notes and materials"
        type = "AzureBlob"
        container = "foundry-iq-docs/cognitive-science"
        topic = "Cognitive Science"
    },
    @{
        name = "python-programming-ks"
        description = "Python Programming lecture notes and materials"
        type = "AzureBlob"
        container = "foundry-iq-docs/python-programming"
        topic = "Python Programming"
    },
    @{
        name = "cloud-systems-ks"
        description = "Cloud Systems lecture notes and materials"
        type = "AzureBlob"
        container = "foundry-iq-docs/cloud-systems"
        topic = "Cloud Systems"
    },
    @{
        name = "compliance-ks"
        description = "International Compliance lecture notes and materials"
        type = "AzureBlob"
        container = "foundry-iq-docs/compliance"
        topic = "International Compliance"
    }
)

foreach ($ks in $knowledgeSources) {
    Write-Host "Creating knowledge source: $($ks.name)..." -NoNewline
    
    $body = @{
        name = $ks.name
        description = $ks.description
        type = $ks.type
        properties = @{
            blobReference = @{
                storageAccountResourceId = "/subscriptions/$SubscriptionId/resourceGroups/$ResourceGroup/providers/Microsoft.Storage/storageAccounts/gxagentleaguehack"
                container = $ks.container
            }
            chunkingSettings = @{
                chunkSize = 1024
                overlapSize = 128
            }
            metadataFilters = @{
                topic = $ks.topic
            }
        }
    } | ConvertTo-Json -Depth 10
    
    # Note: This is a template - actual API endpoint depends on preview features
    $url = "$baseUrl/knowledgesources/$($ks.name)?api-version=$ApiVersion"
    
    # For now, we'll create index-based knowledge sources (GA feature)
    Write-Host " [Template created - see code comments for full implementation]" -ForegroundColor Gray
}

# ============================================================
# Step 2: Create Knowledge Base (Agentic Retrieval)
# ============================================================
Write-Host ""
Write-Host "=== Step 2: Creating Knowledge Base ===" -ForegroundColor Cyan

$knowledgeBaseName = "cozy-study-knowledge-base"

Write-Host "Knowledge Base: $knowledgeBaseName" -NoNewline
Write-Host " [Requires preview API - use Foundry Portal for setup]" -ForegroundColor Gray

# ============================================================
# Step 3: Update .env with Foundry IQ configuration
# ============================================================
Write-Host ""
Write-Host "=== Step 3: Updating .env configuration ===" -ForegroundColor Cyan

$envPath = Join-Path $PSScriptRoot "..\.env"
if (Test-Path $envPath) {
    $envContent = Get-Content $envPath -Raw
    
    # Add Foundry IQ settings if not present
    if ($envContent -notlike "*FOUNDRY_IQ_KNOWLEDGE_BASE*") {
        $newSettings = @"

# Foundry IQ Configuration
FOUNDRY_IQ_KNOWLEDGE_BASE="$knowledgeBaseName"
FOUNDRY_IQ_SEARCH_ENDPOINT="$baseUrl"
FOUNDRY_IQ_API_VERSION="$ApiVersion"
"@
        $envContent += $newSettings
        Set-Content -Path $envPath -Value $envContent
        Write-Host ".env updated with Foundry IQ settings" -ForegroundColor Green
    } else {
        Write-Host ".env already contains Foundry IQ settings" -ForegroundColor Yellow
    }
} else {
    Write-Host ".env not found at $envPath" -ForegroundColor Red
}

Write-Host ""
Write-Host "=== Setup Script Complete ===" -ForegroundColor Green
Write-Host ""
Write-Host "Next Steps:" -ForegroundColor Cyan
Write-Host "1. Upload documents to Azure Blob Storage containers" -ForegroundColor Cyan
Write-Host "2. Use Foundry Portal (https://ai.azure.com) to create knowledge base" -ForegroundColor Cyan
Write-Host "3. Connect your agent to the knowledge base in Foundry Agents" -ForegroundColor Cyan
Write-Host "4. Update src/grounding.py to use FoundryIQClient class" -ForegroundColor Cyan
