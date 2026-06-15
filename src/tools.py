from agent_framework import tool
from src.grounding import grounding, FOUNDRY_IQ_AVAILABLE
from src.telemetry import telemetry

@tool
def query_foundry_iq(query: str, topic: str = None) -> str:
    """
    Queries Azure Foundry IQ knowledge base for grounded information.
    
    Implements proper Foundry IQ integration per Microsoft documentation:
    https://learn.microsoft.com/en-us/azure/foundry/agents/concepts/what-is-foundry-iq
    
    Foundry IQ workflow:
    1. Knowledge sources - connections to data stores (Azure Blob, SharePoint, etc.)
    2. Knowledge base - references knowledge sources, configures agentic retrieval
    3. Agent connected to knowledge base
    4. Queries return grounded responses with citations
    
    Args:
        query: Search query (e.g., "recursion", "stack frame", "encapsulation")
        topic: Selected topic for STRICT isolation - ensures NO cross-topic mixing
    
    Returns:
        Grounding context and relevant excerpts from the knowledge base
    """
    from src.framework import CURRENT_ACTIVE_TOPIC, topic_matches
    active_topic = topic or CURRENT_ACTIVE_TOPIC
    
    # Check if Foundry IQ cloud is available
    if FOUNDRY_IQ_AVAILABLE:
        telemetry.log(f"Using FoundryIQ cloud search for '{query}' ({active_topic})", "Tool")
    else:
        telemetry.log(f"Using local fallback search for '{query}' ({active_topic})", "Tool")
    
    # Search with STRICT topic filtering
    results = grounding.search(query, limit=3, topic=active_topic)
    
    if not results:
        return f"No grounding found for '{query}'. Please rephrase or try a different topic."
    
    # Ensure notes ONLY return content for selected topic - double-check filtering
    filtered_results = []
    for r in results:
        if topic_matches(r.get("section", ""), active_topic, r.get("section", "")):
            filtered_results.append(r)
    
    if not filtered_results:
        return f"No grounding found for '{query}' under topic '{active_topic}'."
    
    # Format results with Markdown styling
    formatted_results = []
    for r in filtered_results:
        source_info = ""
        if r.get("source"):
            source_info = f"\n_Source: {r['source']}_"
        elif r.get("topic"):
            source_info = f"\n_Topic: {r['topic']}_"
        
        formatted_results.append(
            f"### {r['section']}\n\n{r['text']}\n\n_Relevance: {r['relevance']:.2f}_{source_info}"
        )
    
    telemetry.log(f"query_foundry_iq: '{query}' ({active_topic}) returned {len(filtered_results)} results", "Tool")
    return "\n\n---\n\n".join(formatted_results)


@tool
def get_study_strategy(topic: str, learner_level: str = "intermediate") -> str:
    """
    Generates a personalized study strategy for a given CS topic.
    
    Args:
        topic: Programming topic (e.g., "recursion", "OOP", "list comprehensions")
        learner_level: Experience level ("beginner", "intermediate", "advanced")
    
    Returns:
        A structured study plan with recommended resources and exercises
    """
    strategy = {
        "recursion": {
            "beginner": "Start with factorial. Trace execution on paper. Draw call stack diagrams.",
            "intermediate": "Implement quicksort. Understand tail recursion and stack overflow risks.",
            "advanced": "Study continuation-passing style and trampolining for stack safety."
        },
        "oop": {
            "beginner": "Create a simple Student class with __init__ and study() method.",
            "intermediate": "Build inheritance hierarchies. Practice method overriding and super().",
            "advanced": "Design metaprogramming patterns using __getattr__ and descriptors."
        },
        "list_comprehensions": {
            "beginner": "Compare list() loops to comprehension syntax. Measure memory with sys.getsizeof().",
            "intermediate": "Convert nested loops to comprehensions. Try generator expressions.",
            "advanced": "Chain generators with map/filter. Optimize pipeline performance."
        }
    }
    
    topic_lower = topic.lower().replace(" ", "_")
    plan = strategy.get(topic_lower, {}).get(learner_level, "Consult FoundryIQ for topic details.")
    
    telemetry.log(f"get_study_strategy: {topic} ({learner_level})", "Tool")
    return f"📚 Study Strategy for {topic} ({learner_level}):\n{plan}"
