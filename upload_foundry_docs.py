# Upload documents to Foundry IQ knowledge base with correct topic names
import os
import requests
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

SEARCH_ENDPOINT = os.getenv("FOUNDRY_IQ_SEARCH_ENDPOINT", "").strip()
API_KEY = os.getenv("FOUNDRY_IQ_API_KEY", "").strip()
API_VERSION = "2024-07-01"
KB_NAME = "cozy-study-knowledge-base"

# Map filename keys to proper topic names (matching app.py _discover_topics)
TOPIC_MAP = {
    "python_cs": "Python Programming",
    "cloud_architecture": "Cloud Architecture",
    "international_compliance": "International Compliance",
    "cognitive_science": "Cognitive Science",
    "antitrust_metrics": "Antitrust Metrics"
}

if not SEARCH_ENDPOINT or not API_KEY:
    print("ERROR: Missing FOUNDRY_IQ_SEARCH_ENDPOINT or FOUNDRY_IQ_API_KEY in .env")
    exit(1)

print(f"Endpoint: {SEARCH_ENDPOINT}")
print(f"Knowledge Base: {KB_NAME}")

# Read all topic files
DATA_DIR = Path(__file__).parent / "data"
documents = []

for path in DATA_DIR.glob("topic_*.txt"):
    try:
        content = path.read_text(encoding="utf-8").strip()
        if not content:
            continue
        
        # Extract topic key from filename
        topic_key = path.stem.replace("topic_", "")
        
        # Map to proper topic name
        topic_name = TOPIC_MAP.get(topic_key, topic_key.replace("_", " ").title())
        
        # Split content into sections (skip markdown headers)
        sections = []
        current_section = []
        for line in content.split("\n"):
            if line.startswith("#"):
                if current_section:
                    sections.append(" ".join(current_section))
                    current_section = []
            elif line.strip():
                current_section.append(line.strip())
        if current_section:
            sections.append(" ".join(current_section))
        
        for i, section in enumerate(sections):
            doc_id = f"{path.stem}_section_{i}"
            documents.append({
                "id": doc_id,
                "content": section[:4000],
                "topic": topic_name,
                "source": path.name
            })
        
        print(f"  ✓ {path.name}: {len(sections)} sections -> {topic_name}")
    except Exception as e:
        print(f"  ✗ Error reading {path.name}: {e}")

if not documents:
    print("No documents to upload!")
    exit(1)

print(f"\nUploading {len(documents)} documents to {KB_NAME}...")

# Upload in batches of 100
batch_size = 100
url = f"{SEARCH_ENDPOINT}/indexes/{KB_NAME}/docs/index?api-version={API_VERSION}"
headers = {"api-key": API_KEY, "Content-Type": "application/json"}

for i in range(0, len(documents), batch_size):
    batch = documents[i:i+batch_size]
    payload = {"value": batch}
    
    try:
        response = requests.post(url, headers=headers, json=payload, timeout=60)
        if response.status_code in [200, 201]:
            print(f"  Batch {i//batch_size + 1}: Uploaded {len(batch)} documents")
        else:
            print(f"  Batch {i//batch_size + 1}: Error {response.status_code} - {response.text[:200]}")
    except Exception as e:
        print(f"  Batch {i//batch_size + 1}: Exception - {e}")

print(f"\n✅ Upload complete! Total: {len(documents)} documents")

# Test query for each topic
print("\nTesting queries by topic...")
test_url = f"{SEARCH_ENDPOINT}/indexes/{KB_NAME}/docs/search?api-version={API_VERSION}"

for topic_name in set(d["topic"] for d in documents):
    test_payload = {
        "search": "*",
        "filter": f"topic eq '{topic_name}'",
        "top": 2,
        "select": "id,content,topic,source"
    }
    
    try:
        response = requests.post(test_url, headers=headers, json=test_payload, timeout=30)
        if response.status_code == 200:
            results = response.json()
            count = len(results.get("value", []))
            print(f"  ✓ {topic_name}: {count} documents")
        else:
            print(f"  ✗ {topic_name}: Error {response.status_code}")
    except Exception as e:
        print(f"  ✗ {topic_name}: Exception - {e}")
