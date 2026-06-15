from src.framework import run_with_mcp


class SchedulerAgent:
    async def generate_plan(self, forgetting_rate: float = 0.05, learner_id: str = "default_learner") -> str:
        prompt = (
            "You are the Curriculum Architect Scheduler. Build a concise 3-step plan using MCP workload signals, "
            f"memory context, and grounded references. forgetting_rate={forgetting_rate}."
        )
        return await run_with_mcp(prompt, learner_id=learner_id)


scheduler_agent = SchedulerAgent()
