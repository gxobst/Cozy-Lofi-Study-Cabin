import json
from pathlib import Path

from mcp.server.fastmcp import FastMCP

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
mcp = FastMCP("cozy-cabin-mcp-server")


@mcp.tool()
def get_student_schedule() -> str:
    """Return the student's workload signals for MCP-based local tool execution."""
    path = DATA_DIR / "work_activity_signals.json"
    if not path.exists():
        return "{}"
    return path.read_text(encoding="utf-8")


@mcp.tool()
def calculate_cognitive_gap(focus_hours: float, target_hours: float) -> str:
    """Compute a simple workload gap metric for the orchestrator agent."""
    gap = max(target_hours - focus_hours, 0.0)
    status = "on_track" if gap == 0 else "needs_focus"
    payload = {
        "focus_hours": focus_hours,
        "target_hours": target_hours,
        "gap_hours": round(gap, 2),
        "status": status,
    }
    return json.dumps(payload)


@mcp.tool()
def summarize_workload() -> str:
    """Produce a compact JSON summary from local workload signals."""
    raw = get_student_schedule()
    data = json.loads(raw) if raw.strip() else {}
    target = float(data.get("daily_focus_target_hours", 2.0))
    weekly = data.get("weekly_schedule", {})
    meeting_count = sum(len(day_items) for day_items in weekly.values())
    payload = {
        "daily_focus_target_hours": target,
        "weekly_meeting_count": meeting_count,
        "tracked_days": len(weekly),
    }
    return json.dumps(payload)


if __name__ == "__main__":
    mcp.run()
