import asyncio
import json
import os
import uuid
import time
from urllib import error, request
from pathlib import Path
from typing import Optional

from agent_framework import Agent, AgentSession, MemoryContextProvider, MemoryFileStore, MCPStdioTool, tool
from agent_framework_openai import OpenAIChatCompletionClient  # Uses /v1/chat/completions (not Responses API)
try:
    from mistralai import Mistral
except ImportError:
    from mistralai.client import Mistral
from azure.core.credentials import AzureKeyCredential
from azure.identity import DefaultAzureCredential
from azure.search.documents import SearchClient

# Global flag: switch to Mistral on first 429
_USE_MISTRAL_FALLBACK = False

MEMORY_OWNER_STATE_KEY = "learner_id"
MEMORY_DIR = Path(__file__).resolve().parent.parent / "data" / "memory"
MEMORY_DIR.mkdir(parents=True, exist_ok=True)
ENV_FILE = Path(__file__).resolve().parent.parent / ".env"
DATA_DIR = Path(__file__).resolve().parent.parent / "data"
CURRENT_ACTIVE_TOPIC = "Python Programming"


def _load_local_env() -> None:
    if not ENV_FILE.exists():
        return

    for raw_line in ENV_FILE.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


def get_credential() -> DefaultAzureCredential:
    return DefaultAzureCredential()


def _get_search_client() -> Optional[SearchClient]:
    _load_local_env()
    endpoint = (os.getenv("AZURE_AI_SEARCH_ENDPOINT") or "").strip()
    index_name = (os.getenv("AZURE_AI_SEARCH_INDEX") or "").strip()
    if not endpoint or not index_name:
        return None

    api_key = (os.getenv("AZURE_AI_SEARCH_API_KEY") or os.getenv("AZURE_SEARCH_API_KEY") or "").strip()
    credential = AzureKeyCredential(api_key) if api_key else get_credential()
    return SearchClient(endpoint=endpoint, index_name=index_name, credential=credential)


def topic_matches(doc_topic: str, selected_topic: str, source: str = "") -> bool:
    doc_topic_clean = doc_topic.lower().strip()
    selected_topic_clean = selected_topic.lower().strip()
    source_clean = source.lower().strip()
    
    if "python" in selected_topic_clean:
        return "python" in doc_topic_clean or "mit_python" in source_clean or "python" in source_clean
    if "cloud" in selected_topic_clean:
        return "cloud" in doc_topic_clean or "cloud" in source_clean
    if "compliance" in selected_topic_clean:
        return "compliance" in doc_topic_clean or "hgb" in doc_topic_clean or "gaap" in doc_topic_clean or "bundesbank" in doc_topic_clean or "compliance" in source_clean
    if "cognitive" in selected_topic_clean:
        return "cognitive" in doc_topic_clean or "cognitive" in source_clean or "science" in doc_topic_clean
    if "antitrust" in selected_topic_clean:
        return "antitrust" in doc_topic_clean or "antitrust" in source_clean
        
    return selected_topic_clean in doc_topic_clean or doc_topic_clean in selected_topic_clean


def build_memory_provider() -> MemoryContextProvider:
    store = MemoryFileStore(
        base_path=MEMORY_DIR,
        owner_state_key=MEMORY_OWNER_STATE_KEY,
    )
    return MemoryContextProvider(store=store)


def build_agent_client() -> OpenAIChatCompletionClient:
    """
    Instantiates Microsoft Agent Framework OpenAI chat completion client
    configured for Mistral direct API.
    Uses /v1/chat/completions endpoint (compatible with Mistral).
    """
    _load_local_env()

    api_key = (os.getenv("MISTRAL_API_KEY") or os.getenv("OPENAI_API_KEY") or "").strip()
    model = (os.getenv("MISTRAL_MODEL") or "mistral-large-latest").strip()
    if not api_key:
        raise RuntimeError(
            "Missing Mistral credentials. Set MISTRAL_API_KEY (or OPENAI_API_KEY) in .env."
        )
    
    return OpenAIChatCompletionClient(
        model=model,
        api_key=api_key,
        base_url="https://api.mistral.ai/v1",
    )


def build_agent_session(learner_id: str) -> AgentSession:
    session = AgentSession()
    session.state[MEMORY_OWNER_STATE_KEY] = learner_id
    return session


@tool
def query_foundry_iq_cloud(query: str, topic: str = None) -> str:
    """
    Queries cloud-based Foundry IQ index (Azure AI Search) for grounded study content.
    """
    from src.framework import CURRENT_ACTIVE_TOPIC
    active_topic = topic or CURRENT_ACTIVE_TOPIC
    client = _get_search_client()
    if client is None:
        from src.tools import query_foundry_iq
        return query_foundry_iq(query, topic=active_topic)

    try:
        # Construct filter string based on selected topic
        filter_str = None
        topic_lower = active_topic.lower()
        if "python" in topic_lower:
            filter_str = "topic eq 'python cs' or topic eq 'python programming'"
        elif "cloud" in topic_lower:
            filter_str = "topic eq 'cloud architecture'"
        elif "compliance" in topic_lower:
            filter_str = "topic eq 'international compliance'"
        elif "cognitive" in topic_lower:
            filter_str = "topic eq 'cognitive science'"
        elif "antitrust" in topic_lower:
            filter_str = "topic eq 'antitrust metrics'"
        else:
            filter_str = "topic eq '" + active_topic.replace("'", "''") + "'"

        results = client.search(search_text=query, filter=filter_str, top=20)
        matched_texts = []
        for item in results:
            doc_topic = str(item.get("topic", ""))
            source = str(item.get("source", ""))
            if topic_matches(doc_topic, active_topic, source):
                content = str(item.get("content", "")).strip()
                if content:
                    matched_texts.append(content)
        if not matched_texts:
            return f"No grounded matches found in Azure AI Search for the selected topic: {active_topic}."
        return "\n\n".join(matched_texts[:3])
    except Exception as exc:
        return f"Error querying cloud search: {exc}"


def ensure_search_documents_indexed() -> int:
    _load_local_env()
    endpoint = os.getenv("AZURE_AI_SEARCH_ENDPOINT", "").strip().rstrip("/")
    index_name = os.getenv("AZURE_AI_SEARCH_INDEX", "").strip()
    api_key = (os.getenv("AZURE_AI_SEARCH_API_KEY") or os.getenv("AZURE_SEARCH_API_KEY") or "").strip()
    if not endpoint or not index_name or not api_key:
        return 0

    documents = []
    for path in DATA_DIR.glob("topic_*"):
        if path.suffix.lower() not in {".txt", ".md", ".csv"}:
            continue
        try:
            content = path.read_text(encoding="utf-8").strip()
        except OSError:
            continue
        if not content:
            continue
        doc_id = f"{path.stem}-{uuid.uuid4().hex[:8]}"
        documents.append(
            {
                "id": doc_id,
                "content": content[:32000],
                "topic": path.stem.replace("topic_", "").replace("_", " "),
                "source": path.name,
                "@search.action": "mergeOrUpload",
            }
        )

    if not documents:
        return 0

    payload = json.dumps({"value": documents}).encode("utf-8")
    ingest_url = f"{endpoint}/indexes/{index_name}/docs/index?api-version=2023-11-01"
    req = request.Request(
        ingest_url,
        data=payload,
        headers={"Content-Type": "application/json", "api-key": api_key},
        method="POST",
    )
    try:
        with request.urlopen(req, timeout=20):
            return len(documents)
    except (error.URLError, error.HTTPError):
        return 0




def is_rate_limit_error(e: Exception) -> bool:
    """Check if exception is a rate limit error. Sets global fallback flag on first occurrence."""
    global _USE_MISTRAL_FALLBACK
    err_str = str(e).lower()
    is_limit = "429" in err_str or "rate limit" in err_str or "rate_limit" in err_str or "too many requests" in err_str or e.__class__.__name__ in ("RateLimitError", "OpenAIError")
    if is_limit:
        _USE_MISTRAL_FALLBACK = True
        print(f"[RATE LIMIT DETECTED] Switching to Mistral fallback for all subsequent calls.")
    return is_limit


async def run_with_mcp(user_query: str, learner_id: str = "default_learner") -> str:
    """Run agent with MCP tools, with Mistral fallback on rate limit."""
    global _USE_MISTRAL_FALLBACK
    _load_local_env()
    
    # If already in fallback mode, use Mistral directly
    if _USE_MISTRAL_FALLBACK:
        try:
            mistral_client = Mistral(api_key=os.environ.get("MISTRAL_API_KEY", ""))
            response = mistral_client.chat.complete(
                model="mistral-large-latest",
                messages=[
                    {"role": "system", "content": "You are The Cozy Lofi Study Cabin orchestrator. Use grounded facts and provide helpful study guidance."},
                    {"role": "user", "content": user_query}
                ]
            )
            return response.choices[0].message.content
        except Exception as e:
            return f"Mistral fallback error: {e}"
    
    # Try primary client first
    try:
        client = build_agent_client()
    except RuntimeError as exc:
        return f"Configuration error: {exc}"

    try:
        async with MCPStdioTool(
            name="cozy_cabin_mcp_client",
            command="python",
            args=["src/mcp_server.py"],
        ) as mcp_tool:
            agent = Agent(
                client=client,
                name="StudyOrchestrator",
                tools=[mcp_tool, query_foundry_iq_cloud],
                context_providers=[build_memory_provider()],
                instructions=(
                    "You are The Cozy Lofi Study Cabin orchestrator. "
                    "Use `query_foundry_iq_cloud` for factual grounded material from Azure AI Search. "
                    "Use MCP tools for workload analytics and scheduling support. "
                    f"Always keep learner_id in context: {learner_id}."
                ),
            )
            session = build_agent_session(learner_id)
            response = await agent.run(user_query, session=session)
            return response.text
    except Exception as e:
        # On rate limit, fall back to direct Mistral SDK call
        if is_rate_limit_error(e):
            print(f"[RATE LIMIT] Falling back to Mistral SDK directly...")
            retries = 5
            backoff = 1.0
            for attempt in range(retries):
                try:
                    mistral_client = Mistral(api_key=os.environ.get("MISTRAL_API_KEY", ""))
                    response = mistral_client.chat.complete(
                        model="mistral-large-latest",
                        messages=[
                            {"role": "system", "content": "You are The Cozy Lofi Study Cabin orchestrator. Use grounded facts and provide helpful study guidance."},
                            {"role": "user", "content": user_query}
                        ]
                    )
                    return response.choices[0].message.content
                except Exception as mistral_err:
                    if attempt == retries - 1:
                        raise mistral_err
                    print(f"  Retry {attempt + 1}/{retries} in {backoff}s...")
                    time.sleep(backoff)
                    backoff *= 2
        else:
            raise e


def run_with_mcp_sync(user_query: str, learner_id: str = "default_learner") -> str:
    return asyncio.run(run_with_mcp(user_query=user_query, learner_id=learner_id))
