from src.framework import run_with_mcp


class DragonFightAgent:
    async def execute_turn(self, action: str, argument: str = "", learner_id: str = "default_learner") -> dict:
        prompt = (
            "You are the Misinformation Dragon referee. "
            "Evaluate the learner move using grounded evidence from Azure AI Search and MCP tool outputs. "
            f"Action: {action}. Argument: {argument}."
        )
        text = await run_with_mcp(prompt, learner_id=learner_id)
        return {"ended": False, "log": text, "result": ""}


dragon_battle_agent = DragonFightAgent()
