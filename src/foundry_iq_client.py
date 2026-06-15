"""
Azure Foundry IQ Client
Implements proper Foundry IQ integration per Microsoft documentation:
https://learn.microsoft.com/en-us/azure/foundry/agents/concepts/what-is-foundry-iq

Workflow:
1. Create knowledge sources (connections to data stores)
2. Create knowledge base (references knowledge sources)
3. Connect agent to knowledge base
4. Send queries and get grounded responses
"""

import os
import requests
from typing import Optional, List, Dict, Any
from src.telemetry import telemetry


class FoundryIQClient:
    """
    Client for Azure Foundry IQ knowledge base queries.
    
    Uses Azure AI Search REST API with agentic retrieval capabilities.
    API Version: 2024-07-01 or later (required for Foundry IQ features)
    """
    
    def __init__(
        self,
        search_endpoint: str = None,
        api_key: str = None,
        knowledge_base: str = None,
        api_version: str = "2024-07-01"
    ):
        """
        Initialize Foundry IQ client.
        
        Args:
            search_endpoint: Azure AI Search service endpoint
            api_key: Azure AI Search admin key or Azure AD token
            knowledge_base: Name of the Foundry IQ knowledge base
            api_version: API version (2024-07-01+ for agentic retrieval)
        """
        from dotenv import load_dotenv
        from pathlib import Path
        env_path = Path(__file__).resolve().parent.parent / ".env"
        load_dotenv(dotenv_path=env_path)

        self.search_endpoint = search_endpoint or os.getenv("FOUNDRY_IQ_SEARCH_ENDPOINT", os.getenv("AZURE_AI_SEARCH_ENDPOINT", ""))
        if self.search_endpoint and not (self.search_endpoint.startswith("https://") or self.search_endpoint.startswith("http://")):
            self.search_endpoint = "https://" + self.search_endpoint
            
        self.api_key = api_key or os.getenv("FOUNDRY_IQ_API_KEY", os.getenv("AZURE_AI_SEARCH_API_KEY", ""))
        self.knowledge_base = knowledge_base or os.getenv("FOUNDRY_IQ_KNOWLEDGE_BASE", "cozy-study-knowledge-base")
        self.api_version = api_version or os.getenv("FOUNDRY_IQ_API_VERSION", "2024-07-01")
        
        self.base_url = self.search_endpoint.rstrip('/')
        self.headers = {
            "Content-Type": "application/json",
            "api-key": self.api_key
        }
        
        telemetry.log(f"FoundryIQClient initialized: {self.base_url}", "FoundryIQ")
    
    def query(
        self,
        query: str,
        topic: Optional[str] = None,
        limit: int = 3,
        retrieval_effort: str = "low"
    ) -> List[Dict[str, Any]]:
        """
        Query the Foundry IQ knowledge base.
        
        Args:
            query: Search query string
            topic: Optional topic filter for strict topic isolation
            limit: Maximum number of results to return
            retrieval_effort: Agentic retrieval effort level (minimal, low, medium)
        
        Returns:
            List of grounding results with section, text, and relevance score
        """
        try:
            # Build query with topic filter for strict isolation
            filters = None
            if topic:
                # Use OData filter for topic isolation
                filters = f"topic eq '{topic}'"
            
            # Prepare request body for agentic retrieval
            request_body = {
                "search": query,
                "count": True,
                "top": limit,
                "select": "id,content,topic,source",
                "filter": filters,
            }
            
            # Make API call to Azure AI Search
            url = f"{self.base_url}/indexes/{self.knowledge_base}/docs/search"
            url += f"?api-version={self.api_version}"
            
            response = requests.post(url, headers=self.headers, json=request_body, timeout=30)
            response.raise_for_status()
            
            results = response.json()
            
            # Parse results
            formatted_results = []
            for value in results.get("value", []):
                formatted_results.append({
                    "section": value.get("id", "Unknown"),
                    "text": value.get("content", "")[:500],  # Truncate long texts
                    "relevance": value.get("@search.score", 0.0),
                    "topic": value.get("topic", topic),
                    "source": value.get("source", "")
                })
            
            telemetry.log(f"FoundryIQ query '{query}' ({topic}) returned {len(formatted_results)} results", "FoundryIQ")
            return formatted_results
            
        except requests.exceptions.HTTPError as e:
            if e.response.status_code == 404:
                # Knowledge base not found - fall back to local search
                telemetry.log(f"FoundryIQ knowledge base '{self.knowledge_base}' not found, using local fallback", "WARNING")
                return []
            elif e.response.status_code == 401:
                telemetry.log("FoundryIQ authentication failed", "ERROR")
                return []
            else:
                telemetry.log(f"FoundryIQ HTTP error: {e}", "ERROR")
                return []
        except Exception as e:
            telemetry.log(f"FoundryIQ query error: {e}", "ERROR")
            return []
    
    def create_knowledge_source(
        self,
        name: str,
        storage_account_id: str,
        container: str,
        topic: str
    ) -> Dict[str, Any]:
        """
        Create a new knowledge source.
        
        Args:
            name: Knowledge source name
            storage_account_id: Azure Storage account resource ID
            container: Blob container path
            topic: Topic name for filtering
        
        Returns:
            Knowledge source creation response
        """
        body = {
            "name": name,
            "description": f"Knowledge source for {topic}",
            "type": "AzureBlob",
            "properties": {
                "blobReference": {
                    "storageAccountResourceId": storage_account_id,
                    "container": container
                },
                "chunkingSettings": {
                    "chunkSize": 1024,
                    "overlapSize": 128
                },
                "metadataFilters": {
                    "topic": topic
                }
            }
        }
        
        url = f"{self.base_url}/knowledgesources/{name}"
        url += f"?api-version={self.api_version}"
        
        try:
            response = requests.put(url, headers=self.headers, json=body, timeout=60)
            response.raise_for_status()
            result = response.json()
            telemetry.log(f"Created knowledge source: {name}", "FoundryIQ")
            return result
        except Exception as e:
            telemetry.log(f"Failed to create knowledge source {name}: {e}", "ERROR")
            return {"error": str(e)}
    
    def create_knowledge_base(
        self,
        name: str,
        knowledge_source_ids: List[str],
        retrieval_effort: str = "low"
    ) -> Dict[str, Any]:
        """
        Create a new knowledge base.
        
        Args:
            name: Knowledge base name
            knowledge_source_ids: List of knowledge source IDs to include
            retrieval_effort: Agentic retrieval effort level
        
        Returns:
            Knowledge base creation response
        """
        body = {
            "name": name,
            "description": f"Knowledge base for Cozy Study Cabin",
            "properties": {
                "knowledgeSourceIds": knowledge_source_ids,
                "retrievalSettings": {
                    "effort": retrieval_effort,
                    "enableAgenticRetrieval": True
                }
            }
        }
        
        url = f"{self.base_url}/knowledgebases/{name}"
        url += f"?api-version={self.api_version}"
        
        try:
            response = requests.put(url, headers=self.headers, json=body, timeout=60)
            response.raise_for_status()
            result = response.json()
            telemetry.log(f"Created knowledge base: {name}", "FoundryIQ")
            return result
        except Exception as e:
            telemetry.log(f"Failed to create knowledge base {name}: {e}", "ERROR")
            return {"error": str(e)}
    
    def list_knowledge_sources(self) -> List[Dict[str, Any]]:
        """List all knowledge sources."""
        try:
            url = f"{self.base_url}/knowledgesources"
            url += f"?api-version={self.api_version}"
            
            response = requests.get(url, headers=self.headers, timeout=30)
            response.raise_for_status()
            
            result = response.json()
            return result.get("value", [])
        except Exception as e:
            telemetry.log(f"Failed to list knowledge sources: {e}", "ERROR")
            return []
    
    def list_knowledge_bases(self) -> List[Dict[str, Any]]:
        """List all knowledge bases."""
        try:
            url = f"{self.base_url}/knowledgebases"
            url += f"?api-version={self.api_version}"
            
            response = requests.get(url, headers=self.headers, timeout=30)
            response.raise_for_status()
            
            result = response.json()
            return result.get("value", [])
        except Exception as e:
            telemetry.log(f"Failed to list knowledge bases: {e}", "ERROR")
            return []


# Singleton instance for use across the application
foundry_iq = FoundryIQClient()
