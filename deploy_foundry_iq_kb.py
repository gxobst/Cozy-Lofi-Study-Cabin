# Deploy Foundry IQ Knowledge Base
# Run: python deploy_foundry_iq_kb.py

import os
import json
import requests
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

# Configuration from .env
SEARCH_ENDPOINT = os.getenv("FOUNDRY_IQ_SEARCH_ENDPOINT", "").strip()
API_KEY = os.getenv("FOUNDRY_IQ_API_KEY", "").strip()
API_VERSION = os.getenv("FOUNDRY_IQ_API_VERSION", "2024-07-01").strip()
KB_NAME = os.getenv("FOUNDRY_IQ_KNOWLEDGE_BASE", "cozy-study-knowledge-base").strip()

if not SEARCH_ENDPOINT or not API_KEY:
    print("ERROR: Missing FOUNDRY_IQ_SEARCH_ENDPOINT or FOUNDRY_IQ_API_KEY in .env")
    exit(1)

# Extract search service name from endpoint
# e.g., https://gx-agent-league-hack-search.search.windows.net -> gx-agent-league-hack-search
service_name = SEARCH_ENDPOINT.replace("https://", "").replace(".search.windows.net", "").strip()

print(f"Search Service: {service_name}")
print(f"Endpoint: {SEARCH_ENDPOINT}")
print(f"Knowledge Base: {KB_NAME}")
print(f"API Version: {API_VERSION}")
print()

# Check if knowledge base exists
print("Checking if knowledge base exists...")
kb_url = f"{SEARCH_ENDPOINT}/indexes/{KB_NAME}?api-version={API_VERSION}"
headers = {"api-key": API_KEY}

try:
    response = requests.get(kb_url, headers=headers, timeout=10)
    if response.status_code == 200:
        print(f"✓ Knowledge base '{KB_NAME}' already exists!")
        exit(0)
    elif response.status_code == 404:
        print(f"Knowledge base '{KB_NAME}' not found. Creating...")
    else:
        print(f"Error checking KB: {response.status_code} - {response.text}")
        exit(1)
except Exception as e:
    print(f"Error: {e}")
    exit(1)

# Create knowledge base index
print("\nCreating knowledge base index...")

index_definition = {
    "name": KB_NAME,
    "fields": [
        {
            "name": "id",
            "type": "Edm.String",
            "key": True,
            "filterable": True,
            "sortable": True,
            "facetable": False,
            "searchable": False
        },
        {
            "name": "content",
            "type": "Edm.String",
            "searchable": True,
            "filterable": True,
            "sortable": False,
            "facetable": False
        },
        {
            "name": "topic",
            "type": "Edm.String",
            "searchable": True,
            "filterable": True,
            "sortable": True,
            "facetable": True
        },
        {
            "name": "source",
            "type": "Edm.String",
            "searchable": True,
            "filterable": True,
            "sortable": False,
            "facetable": True
        }
    ]
}

try:
    response = requests.put(
        kb_url,
        headers=headers,
        json=index_definition,
        timeout=30
    )
    
    if response.status_code == 201:
        print(f"✓ Knowledge base '{KB_NAME}' created successfully!")
    elif response.status_code == 204:
        print(f"✓ Knowledge base '{KB_NAME}' updated successfully!")
    else:
        print(f"Error creating KB: {response.status_code} - {response.text}")
        exit(1)
except Exception as e:
    print(f"Error: {e}")
    exit(1)

# Upload documents from data folder
print("\nUploading documents...")

DATA_DIR = Path(__file__).parent / "data"
documents = []

for path in DATA_DIR.glob("topic_*.txt"):
    try:
        content = path.read_text(encoding="utf-8").strip()
        if not content:
            continue
        
        topic = path.stem.replace("topic_", "").replace("_", " ")
        doc_id = f"{path.stem}"
        
        documents.append({
            "id": doc_id,
            "content": content[:32000],
            "topic": topic,
            "source": path.name
        })
        print(f"  Added: {path.name} -> {topic}")
    except Exception as e:
        print(f"  Error reading {path.name}: {e}")

if not documents:
    print("No documents found to upload.")
    exit(0)

# Upload documents
print(f"\nUploading {len(documents)} documents...")
upload_url = f"{SEARCH_ENDPOINT}/indexes/{KB_NAME}/docs/index?api-version={API_VERSION}"

payload = {"value": documents}

try:
    response = requests.post(
        upload_url,
        headers=headers,
        json=payload,
        timeout=60
    )
    
    if response.status_code in [200, 201]:
        print(f"✓ Successfully uploaded {len(documents)} documents!")
    else:
        print(f"Error uploading documents: {response.status_code} - {response.text}")
        exit(1)
except Exception as e:
    print(f"Error: {e}")
    exit(1)

print("\n✅ Foundry IQ Knowledge Base setup complete!")
print(f"   - Knowledge Base: {KB_NAME}")
print(f"   - Documents: {len(documents)}")
