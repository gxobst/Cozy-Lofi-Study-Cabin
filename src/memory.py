from pathlib import Path

from agent_framework import MemoryContextProvider, MemoryFileStore

MEMORY_OWNER_STATE_KEY = "learner_id"
MEMORY_STORE_DIR = Path(__file__).resolve().parent.parent / "data" / "memory"
SESSION_MEMORY_FILE = Path(__file__).resolve().parent.parent / "data" / "session_memory.json"


def _default_session(learner_id: str) -> dict:
    return {
        "learner_id": learner_id,
        "streak": 1,
        "xp": 0,
        "weekly_xp": [0, 0, 0, 0, 0, 0, 0],
        "entropy_history": [1.0],
        "topic_times": {
            "topic_python_cs": 1.0,
            "topic_cloud_architecture": 1.0,
            "topic_international_compliance": 1.0,
            "topic_cognitive_science": 1.0,
        },
        "memory_strength": 2.0,
        "badges": [],
        "quiz_mistakes": [],
        "dragon_hp": 260,
        "player_hp": 200,
        "dragon_turn": 1,
    }


_store = MemoryFileStore(
    base_path=MEMORY_STORE_DIR,
    owner_state_key=MEMORY_OWNER_STATE_KEY,
)


def get_memory_provider(learner_id: str) -> MemoryContextProvider:
    """Return an official ``MemoryContextProvider`` backed by ``MemoryFileStore``."""
    return MemoryContextProvider(store=_store)


def load_session(learner_id: str) -> dict:
    SESSION_MEMORY_FILE.parent.mkdir(parents=True, exist_ok=True)
    if not SESSION_MEMORY_FILE.exists():
        SESSION_MEMORY_FILE.write_text("{}", encoding="utf-8")

    try:
        all_sessions = __import__("json").loads(
            SESSION_MEMORY_FILE.read_text(encoding="utf-8") or "{}"
        )
    except __import__("json").JSONDecodeError:
        all_sessions = {}

    session = all_sessions.get(learner_id, {})
    base = _default_session(learner_id)
    merged = {**base, **session}
    merged["topic_times"] = {**base["topic_times"], **session.get("topic_times", {})}
    merged["weekly_xp"] = (
        list(session.get("weekly_xp", base["weekly_xp"]))[:7] or base["weekly_xp"]
    )
    merged["entropy_history"] = (
        list(session.get("entropy_history", base["entropy_history"]))
        or base["entropy_history"]
    )
    return merged


def save_session(session: dict) -> None:
    SESSION_MEMORY_FILE.parent.mkdir(parents=True, exist_ok=True)
    if not SESSION_MEMORY_FILE.exists():
        SESSION_MEMORY_FILE.write_text("{}", encoding="utf-8")

    try:
        all_sessions = __import__("json").loads(
            SESSION_MEMORY_FILE.read_text(encoding="utf-8") or "{}"
        )
    except __import__("json").JSONDecodeError:
        all_sessions = {}

    learner_id = session.get("learner_id", "default_learner")
    all_sessions[learner_id] = session
    SESSION_MEMORY_FILE.write_text(
        __import__("json").dumps(all_sessions, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
