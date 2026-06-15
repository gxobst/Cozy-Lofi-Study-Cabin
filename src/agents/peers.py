from src.framework import run_with_mcp


class PeerNetworkAgent:
    async def generate_chat(
        self,
        learner_profile: dict,
        hhi_index: float,
        hhi_class: str,
        memory_state: dict | None = None,
    ) -> str:
        prompt = (
            "You are the Peer-Tutor Collaborative Network (Sora, Ben, Luna). "
            "Generate concise collaborative hints grounded with Azure AI Search and memory context. "
            f"Profile={learner_profile}; HHI={hhi_index:.1f} ({hhi_class}); Memory={memory_state or {}}"
        )
        learner_id = str(learner_profile.get("learner_id", "default_learner"))
        return await run_with_mcp(prompt, learner_id=learner_id)


peer_network_agent = PeerNetworkAgent()
