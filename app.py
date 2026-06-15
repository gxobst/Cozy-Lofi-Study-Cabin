import html
import math
import re
from datetime import UTC, datetime
from pathlib import Path

from dotenv import load_dotenv
load_dotenv()

import os
import time

try:
    from mistralai import Mistral
except ImportError:
    from mistralai.client import Mistral

mistral_client = Mistral(api_key=os.environ.get("MISTRAL_API_KEY", ""))

def is_rate_limit(e: Exception) -> bool:
    err_str = str(e).lower()
    return "429" in err_str or "rate limit" in err_str or "rate_limit" in err_str or "too many requests" in err_str or e.__class__.__name__ in ("RateLimitError", "OpenAIError")

import gradio as gr
from matplotlib.figure import Figure

from src.agents.alchemist import alchemist_agent
from src.agents.dragon import dragon_battle_agent
from src.agents.peers import peer_network_agent
from src.framework import ensure_search_documents_indexed, run_with_mcp
from src.math_engines import calculate_boss_damage, calculate_dragon_attack, calculate_retention_decay, calculate_study_diversity
from src.memory import load_session, save_session

DEFAULT_TOPIC_PROMPTS = {
    "Python Programming": "Python OOP recursion dunder methods Big-O complexity",
    "Cloud Architecture": "distributed caching horizontal auto-scaling SRE cascading failures",
    "International Compliance": "HGB 248 German accounting US GAAP pension discount rates",
}

DATA_DIR = Path(__file__).resolve().parent / "data"


def _discover_topics() -> dict[str, str]:
    discovered: dict[str, str] = {}
    if DATA_DIR.exists():
        for path in DATA_DIR.glob("topic_*"):
            if path.suffix.lower() not in {".txt", ".md", ".csv", ".pdf", ".docx", ".xlsx", ".pptx"}:
                continue
            key = path.stem.replace("topic_", "")
            label = key.replace("_", " ").title()
            if label == "Python Cs":
                label = "Python Programming"
            discovered[label] = key.replace("_", " ")
    for default_name, default_prompt in DEFAULT_TOPIC_PROMPTS.items():
        if default_name in discovered:
            discovered[default_name] = default_prompt
        else:
            discovered[default_name] = default_prompt
    return dict(sorted(discovered.items(), key=lambda item: item[0]))


TOPIC_PROMPTS = _discover_topics()

TOPIC_ALIASES = {
    "python": "Python Programming",
    "python_cs": "Python Programming",
    "python cs": "Python Programming",
    "cloud": "Cloud Architecture",
    "cloud_architecture": "Cloud Architecture",
    "cloud architecture": "Cloud Architecture",
    "compliance": "International Compliance",
    "international_compliance": "International Compliance",
    "international compliance": "International Compliance",
    "cognitive": "Cognitive Science",
    "cognitive_science": "Cognitive Science",
    "cognitive science": "Cognitive Science",
    "antitrust": "Antitrust Metrics",
    "antitrust_metrics": "Antitrust Metrics",
    "antitrust metrics": "Antitrust Metrics",
}

# Subtopic mappings for granular explanations
SUBTOPIC_MAP = {
    "Python Programming": [
        "Recursion and base cases",
        "OOP principles (encapsulation, inheritance, polymorphism)",
        "Dunder methods and operator overloading",
        "Big-O complexity analysis",
        "Decorators and closures",
        "Generators and iterators",
    ],
    "Cloud Architecture": [
        "Distributed caching strategies",
        "Horizontal vs vertical auto-scaling",
        "Circuit breaker pattern",
        "Load balancing algorithms",
        "Event-driven architecture",
        "Microservices communication patterns",
    ],
    "International Compliance": [
        "HGB §248 development cost capitalization",
        "US GAAP vs IFRS revenue recognition",
        "Bundesbank pension discount rates",
        "Deferred tax accounting",
        "Fair value measurement",
        "Lease accounting (IFRS 16 / ASC 842)",
    ],
    "Cognitive Science": [
        "Ebbinghaus forgetting curve",
        "Memory strength and decay stability",
        "Shannon entropy for study diversity",
        "Present Value of Knowledge (PVK)",
        "Spacing effect and active recall",
    ],
    "Antitrust Metrics": [
        "Herfindahl-Hirschman Index (HHI)",
        "US DOJ/FTC concentration signals",
        "US HSR Act triggers",
        "EU Merger Regulation (EUMR)",
        "Practical compliance checklist",
    ],
}


def _get_subtopics(topic: str) -> list[str]:
    """Return subtopics for a given main topic."""
    return SUBTOPIC_MAP.get(topic, [f"Introduction to {topic}", f"Advanced {topic} concepts", f"{topic} best practices", f"{topic} case studies"])


DRAGON_CLAIMS = [
    "Recursion does not need a base case if your machine is powerful.",
    "Write-back caching always guarantees strict consistency.",
    "US GAAP capitalization rules are equivalent to HGB §248.",
]

FLASHCARDS = [
    ("What makes recursion terminate?", "A valid base case that returns without more recursive calls."),
    ("Why use a circuit breaker?", "It fails fast and prevents cascading failures across services."),
    ("HGB §248 vs US GAAP (dev costs)?", "HGB can allow capitalization; US GAAP generally expenses R&D."),
]

FLASHCARDS_MAP = {
    "Python Programming": [
        ("What makes recursion terminate?", "A valid base case that returns without more recursive calls."),
        ("What is the difference between __str__ and __repr__ in Python?", "__repr__ is for developers (unambiguous, code-like), while __str__ is for end-users (readable text)."),
        ("What is the time complexity of appending to a Python list?", "Amortized O(1) time complexity.")
    ],
    "Cloud Architecture": [
        ("Why use a circuit breaker?", "It fails fast and prevents cascading failures across services."),
        ("What is horizontal auto-scaling?", "Adding more instances of a service rather than upgrading existing hardware."),
        ("What is write-through caching?", "Data is written to cache and backend storage simultaneously for consistency.")
    ],
    "International Compliance": [
        ("HGB §248 vs US GAAP (dev costs)?", "HGB can allow capitalization; US GAAP generally expenses R&D."),
        ("What is Bundesbank pension discount rate curve?", "A set of discount rates based on high-quality corporate bond yields used to value pension liabilities."),
        ("What is deferred tax accounting?", "Accounting for future tax consequences of temporary differences between carrying amounts and tax bases.")
    ],
    "Cognitive Science": [
        ("What is the Ebbinghaus Forgetting Curve?", "Models the exponential decay of memory retention over time: R = exp(-t/S)."),
        ("What is Shannon Entropy in studying?", "A measure of study time diversity across different topics."),
        ("What is the Present Value of Knowledge (PVK)?", "A model that discounts projected future knowledge gains by the forgetting rate.")
    ],
    "Antitrust Metrics": [
        ("What is the Herfindahl-Hirschman Index (HHI)?", "The sum of the squared market shares of all firms in a market."),
        ("What is a highly concentrated market HHI threshold?", "An HHI score above 2500."),
        ("What is the HSR Act?", "A US law requiring parties to file notifications before completing certain mergers.")
    ],
}

QUIZ_BANK = {
    "Python Programming": [
        {
            "q": "Which mechanism prevents infinite recursion?",
            "options": ["Base case", "Decorator", "Generator", "Context manager"],
            "answer": "Base case",
            "explanation": "A base case is a condition that stops the recursive calls, preventing the function from calling itself infinitely and causing a stack overflow."
        },
        {
            "q": "What is the primary role of `__init__` in OOP?",
            "options": ["Destroy objects", "Initialize instance state", "Enforce inheritance", "Optimize Big-O"],
            "answer": "Initialize instance state",
            "explanation": "The `__init__` method is the constructor in Python OOP. It runs automatically when a new object is instantiated, allowing you to set the initial values of the object's attributes."
        },
        {
            "q": "A linear scan over `n` elements is usually:",
            "options": ["O(log n)", "O(n)", "O(n^2)", "O(1)"],
            "answer": "O(n)",
            "explanation": "A linear scan examines each of the `n` elements one by one, resulting in a time complexity that scales linearly with the input size, represented as O(n)."
        },
        {
            "q": "What does the `__repr__` method return in Python?",
            "options": ["A developer-friendly string representation of the object", "A user-friendly formatted HTML page", "An integer hash code of the object", "A boolean value representing the object's truthiness"],
            "answer": "A developer-friendly string representation of the object",
            "explanation": "The `__repr__` method is designed to return an unambiguous, developer-friendly string representation of an object, which is primarily useful for debugging and logging."
        },
        {
            "q": "What is a closure in Python?",
            "options": ["A nested function that retains access to variables in its enclosing scope", "A statement that terminates a loop early", "A method that deletes an instance from memory", "An import statement that loads a module in a private namespace"],
            "answer": "A nested function that retains access to variables in its enclosing scope",
            "explanation": "A closure is a function object that retains access to variables in its enclosing scope even after the outer function has finished executing."
        }
    ],
    "Cloud Architecture": [
        {
            "q": "Which pattern protects systems from cascading failures?",
            "options": ["Circuit breaker", "Round robin", "Fork-join", "Sticky sessions"],
            "answer": "Circuit breaker",
            "explanation": "The Circuit Breaker pattern prevents an application from repeatedly trying to execute an operation that's likely to fail, shielding downstream services and avoiding cascading failures."
        },
        {
            "q": "Horizontal auto-scaling primarily means:",
            "options": ["Adding RAM to one node", "Adding more instances", "Reducing request volume", "Using one large cache"],
            "answer": "Adding more instances",
            "explanation": "Horizontal scaling (scaling out) involves adding more resource instances (like virtual machines or containers) to handle load, whereas vertical scaling (scaling up) increases the capacity of a single resource."
        },
        {
            "q": "Write-through cache usually emphasizes:",
            "options": ["Eventual consistency only", "Strict sync between cache and DB", "No persistence", "No read latency"],
            "answer": "Strict sync between cache and DB",
            "explanation": "In a write-through cache, data is written to the cache and the underlying database simultaneously, ensuring high write reliability and strict data consistency between both layers."
        },
        {
            "q": "Which of the following is a key advantage of distributed caching?",
            "options": ["Reduced database load and faster read latency", "Guaranteed zero write latency", "Automatic data normalization", "Elimination of all network security concerns"],
            "answer": "Reduced database load and faster read latency",
            "explanation": "Distributed caching stores frequently accessed data in memory across a cluster of servers, drastically reducing the time to fetch data and preventing database bottlenecks."
        },
        {
            "q": "What is a cascading failure in a microservices architecture?",
            "options": ["A failure in one service that triggers failures in other dependent services", "A scheduled database migration rollback", "An automatic scaling down of idle instances", "A parallel execution of service build pipelines"],
            "answer": "A failure in one service that triggers failures in other dependent services",
            "explanation": "Cascading failures occur when one component fails, causing its workload to shift to other components or causing timeouts/errors that propagate to dependent systems, potentially bringing down the entire architecture."
        }
    ],
    "International Compliance": [
        {
            "q": "US GAAP development costs are typically:",
            "options": ["Always capitalized", "Optional capitalization", "Expensed as incurred", "Ignored"],
            "answer": "Expensed as incurred",
            "explanation": "Under US GAAP, research and development costs are generally expensed as they are incurred because of the uncertainty of future economic benefits, with very few exceptions."
        },
        {
            "q": "Under HGB §248, development costs are:",
            "options": ["Never recognized", "Optionally capitalized in many cases", "Always expensed", "Deferred tax only"],
            "answer": "Optionally capitalized in many cases",
            "explanation": "Under German Commercial Code (HGB) § 248 paragraph 2, there is an option (Wahlrecht) to capitalize internally generated development costs for fixed intangible assets, subject to certain exceptions."
        },
        {
            "q": "Bundesbank pension discount rates are compared to GAAP using:",
            "options": ["Gold prices", "Corporate bond yield curves", "Crypto index", "Inventory turnover"],
            "answer": "Corporate bond yield curves",
            "explanation": "The discount rate for pension obligations is determined based on market yields of high-quality corporate bonds to reflect the time value of money."
        },
        {
            "q": "Under IFRS 16 / ASC 842, how are most operating leases recognized on the balance sheet?",
            "options": ["As a Right-of-Use (ROU) asset and a corresponding lease liability", "Only as an annual footnote disclosure", "Directly as a reduction in retained earnings", "As an increase in cash and cash equivalents"],
            "answer": "As a Right-of-Use (ROU) asset and a corresponding lease liability",
            "explanation": "Under modern lease accounting standards (IFRS 16 and ASC 842), lessees must recognize a Right-of-Use asset and a lease liability on the balance sheet for almost all leases, removing off-balance-sheet financing."
        },
        {
            "q": "What is a major difference between US GAAP and IFRS regarding development costs?",
            "options": ["IFRS allows capitalization if specific criteria are met, while US GAAP generally expenses them", "US GAAP allows capitalization for all research projects, while IFRS does not", "IFRS forbids any capitalization of development costs, while US GAAP requires it", "Both require immediate capitalization of all research phase costs"],
            "answer": "IFRS allows capitalization if specific criteria are met, while US GAAP generally expenses them",
            "explanation": "IFRS permits capitalization of development costs if technical feasibility, intent to complete, and ability to generate future economic benefits can be demonstrated (IAS 38). US GAAP requires expensing of almost all R&D costs as incurred."
        }
    ],
    "Cognitive Science": [
        {
            "q": "Who formulated the Forgetting Curve?",
            "options": ["Hermann Ebbinghaus", "Claude Shannon", "Ivan Pavlov", "B.F. Skinner"],
            "answer": "Hermann Ebbinghaus",
            "explanation": "Hermann Ebbinghaus was a German psychologist who pioneered the experimental study of memory, discovering the forgetting curve and the spacing effect."
        },
        {
            "q": "Which formula represents Ebbinghaus decay?",
            "options": ["R = exp(-t / S)", "H = -sum(p * ln(p))", "PV = FV / (1 + r)^n", "E = mc^2"],
            "answer": "R = exp(-t / S)",
            "explanation": "The Ebbinghaus forgetting curve is modeled as R = exp(-t/S), where R is retention (memory retrievability), t is time, and S is relative memory strength."
        },
        {
            "q": "What does Shannon Entropy measure in study patterns?",
            "options": ["Study time diversity", "Memory stability", "Exam difficulty", "Forgetting rate"],
            "answer": "Study time diversity",
            "explanation": "In learning analytics, Shannon Entropy measures the diversity or randomness of study session distribution across different topics over time."
        },
        {
            "q": "How does the spacing effect improve long-term memory retention?",
            "options": ["By spreading learning sessions over time instead of cramming", "By reading the same chapter multiple times in a single sitting", "By avoiding quizzes and relying purely on passive listening", "By only studying when experiencing high stress"],
            "answer": "By spreading learning sessions over time instead of cramming",
            "explanation": "The spacing effect is the phenomenon where learning is greater when studying is spread out over time, as opposed to studying the same amount of time in a single session (cramming)."
        },
        {
            "q": "According to forgetting curve models, how does active recall affect memory stability?",
            "options": ["It flattens the forgetting curve, increasing stability over time", "It accelerates memory decay and reduces retention", "It has no impact compared to passive reading", "It completely eliminates the need for future reviews"],
            "answer": "It flattens the forgetting curve, increasing stability over time",
            "explanation": "Active recall forces the brain to retrieve information, which strengthens neural connections and increases memory stability, thereby flattening the forgetting curve and extending the interval before review is needed."
        }
    ],
    "Antitrust Metrics": [
        {
            "q": "What HHI value indicates a highly concentrated market?",
            "options": ["Above 2500", "Below 1500", "Between 1500 and 2500", "Exactly 0"],
            "answer": "Above 2500",
            "explanation": "According to the DOJ and FTC Merger Guidelines, a market with an HHI (Herfindahl-Hirschman Index) above 2500 is considered highly concentrated."
        },
        {
            "q": "How is HHI calculated?",
            "options": ["Sum of squared market shares", "Sum of market shares", "Average of market shares", "Difference of market shares"],
            "answer": "Sum of squared market shares",
            "explanation": "The Herfindahl-Hirschman Index (HHI) is calculated by squaring the market share of each firm competing in the market and then summing the resulting numbers."
        },
        {
            "q": "What delta value triggers antitrust review in highly concentrated markets?",
            "options": ["Delta > 200", "Delta < 50", "Delta = 100", "Delta = 0"],
            "answer": "Delta > 200",
            "explanation": "In highly concentrated markets, mergers that increase the HHI by more than 200 points are presumed to be likely to enhance market power and trigger strict antitrust review."
        },
        {
            "q": "Which US law requires companies to file premerger notifications with the FTC and DOJ?",
            "options": ["The Hart-Scott-Rodino (HSR) Act", "The Glass-Steagall Act", "The Sarbanes-Oxley Act", "The Dodd-Frank Act"],
            "answer": "The Hart-Scott-Rodino (HSR) Act",
            "explanation": "The Hart-Scott-Rodino Antitrust Improvements Act of 1976 requires parties to transactions meeting certain size thresholds to notify the Federal Trade Commission and the Department of Justice before merging."
        },
        {
            "q": "Under the EU Merger Regulation (EUMR), what is the primary criterion for blocking a merger?",
            "options": ["If it would significantly obstruct effective competition in the common market", "If it involves companies headquartered outside the European Union", "If the transaction value is less than 50 million Euros", "If it does not receive approval from the United Nations"],
            "answer": "If it would significantly obstruct effective competition in the common market",
            "explanation": "The EUMR assesses whether a concentration would significantly impede effective competition (SIEC) in the internal market or a substantial part of it, in particular by creating or strengthening a dominant position."
        }
    ]
}

TROPHIES = ["First Quest", "AI Tamer", "Perfectionist", "Debate Sage", "Memory Monk", "Dragon Slayer"]


def _now_iso() -> str:
    return datetime.now(UTC).isoformat()


def _normalize_topic_times(profile: dict) -> dict[str, float]:
    default_topic_times = {topic: 1.0 for topic in TOPIC_PROMPTS}
    raw = profile.get("topic_times", default_topic_times)
    normalized = default_topic_times.copy()
    for key, value in raw.items():
        key_lower = str(key).lower()
        mapped_key = key
        for alias, full_name in TOPIC_ALIASES.items():
            if alias in key_lower:
                mapped_key = full_name
                break
        if mapped_key in normalized:
            normalized[mapped_key] = max(float(value), 0.0)
    profile["topic_times"] = normalized
    return normalized


def _normalize_profile(profile: dict) -> dict:
    profile["streak"] = int(profile.get("streak", 1))
    profile["xp"] = int(profile.get("xp", 0))
    profile["weekly_xp"] = (list(profile.get("weekly_xp", [])) + [0] * 7)[:7]
    profile["entropy_history"] = list(profile.get("entropy_history", [1.0])) or [1.0]
    profile["badges"] = list(profile.get("badges", []))
    profile["quiz_mistakes"] = list(profile.get("quiz_mistakes", []))
    profile["memory_strength"] = float(profile.get("memory_strength", 2.0))
    profile["dragon_hp"] = int(profile.get("dragon_hp", 260))
    profile["player_hp"] = int(profile.get("player_hp", 200))
    profile["dragon_turn"] = int(profile.get("dragon_turn", 1))
    _normalize_topic_times(profile)
    return profile


def _new_ui_state(learner_id: str) -> dict:
    profile = _normalize_profile(load_session(learner_id))
    return {
        "profile": profile,
        "telemetry": ["System: Cozy Cabin initialized."],
        "mcp_logs": [],
        "flashcards": {"index": 0, "show_back": False, "mastered": []},
        "quiz_cursor": {},
        "peer_chat": "",
        "last_fact_check": "",
        "search_seeded": False,
    }


def _safe_topic_times(profile: dict) -> dict[str, float]:
    return profile.get("topic_times", {topic: 1.0 for topic in TOPIC_PROMPTS})


def _format_short_markdown(text: str, max_bullets: int = 4, max_chars: int = 450) -> str:
    raw = re.sub(r"\s+", " ", text or "").strip()
    if not raw:
        return "- No result returned."
    parts = re.split(r"(?<=[.!?])\s+", raw)
    bullets = []
    for part in parts:
        cleaned = part.strip(" -")
        if cleaned:
            bullets.append(f"- {cleaned}")
        if len(bullets) >= max_bullets:
            break
    out = "\n".join(bullets) if bullets else f"- {raw}"
    return out[:max_chars].rstrip()


def _save_profile(profile: dict) -> None:
    profile["last_updated"] = _now_iso()
    save_session(profile)


def _record_logs(state: dict, step: str, request: dict | None = None, response: str | None = None) -> None:
    timestamp = datetime.now(UTC).strftime("%H:%M:%S")
    state["telemetry"].append(f"[{timestamp}] {step}")
    if request is not None:
        state["mcp_logs"].append(str({"jsonrpc": "2.0", "direction": "request", "ts": timestamp, "payload": request}))
    if response is not None:
        state["mcp_logs"].append(str({"jsonrpc": "2.0", "direction": "response", "ts": timestamp, "result": response[:900]}))


def _streak_ring_html(streak: int) -> str:
    progress = min(max(streak * 8, 5), 100)
    return f"""
    <div class="cozy-card" style="display:flex;justify-content:center;align-items:center;min-height:180px;">
      <div style="width:150px;height:150px;border-radius:50%;background:conic-gradient(#DF826C {progress}%, #E2ECC8 {progress}%);display:flex;align-items:center;justify-content:center;border:2px solid #4F6F52;box-shadow:4px 4px 0 #4F6F52;">
        <div style="width:110px;height:110px;border-radius:50%;background:#FAF6EE;display:flex;flex-direction:column;align-items:center;justify-content:center;border:2px solid #4F6F52;">
          <div style="font-size:28px;">🔥</div>
          <div style="font-weight:700;color:#4F6F52;">{streak} day streak</div>
        </div>
      </div>
    </div>
    """


def _peer_bubble_html(peer_text: str) -> str:
    lines = [line.strip() for line in peer_text.splitlines() if line.strip()]
    if not lines:
        lines = [
            "Sora: Welcome back to the study cabin! We've been analyzing your study logs.",
            "Ben: That's right, we noticed some great progress, but we should make sure we focus on our active topic.",
            "Luna: Remember to pace your learning, balance review with quizzes, and challenge the misinformation dragon when you're ready!"
        ]
    out = ["<div class='cozy-card'>"]
    for line in lines:
        if line.lower().startswith("sora"):
            out.append(f"<div class='bubble-left'>🦊 <b>Sora</b>: {line.split(':', 1)[-1].strip()}</div>")
        elif line.lower().startswith("ben"):
            out.append(f"<div class='bubble-right'>🦫 <b>Ben</b>: {line.split(':', 1)[-1].strip()}</div>")
        elif line.lower().startswith("luna"):
            out.append(f"<div class='bubble-left'>🦉 <b>Luna</b>: {line.split(':', 1)[-1].strip()}</div>")
        else:
            out.append(f"<div class='bubble-right'>{line}</div>")
    out.append("</div>")
    return "".join(out)


def _plot_entropy(topic_times: dict[str, float] | list[float] | None):
    if not isinstance(topic_times, dict):
        topic_times = {topic: 1.0 for topic in TOPIC_PROMPTS}
    fig = Figure(figsize=(6.2, 3.0))
    ax = fig.subplots()
    labels = list(topic_times.keys())
    values = list(topic_times.values())
    ax.bar(labels, values, color="#E2ECC8", edgecolor="#4F6F52", linewidth=2)
    ax.set_facecolor("#FAF6EE")
    fig.patch.set_facecolor("#FAF6EE")
    ax.set_title("Shannon Entropy Inputs (Study Time by Topic)", color="#4F6F52")
    ax.tick_params(axis="x", rotation=15, colors="#4F6F52")
    ax.tick_params(axis="y", colors="#4F6F52")
    for spine in ax.spines.values():
        spine.set_color("#4F6F52")
    fig.tight_layout()
    return fig


def _plot_weekly_progress(weekly_xp: list[int]):
    fig = Figure(figsize=(6.2, 3.0))
    ax = fig.subplots()
    ax.plot(["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"], weekly_xp, marker="o", color="#DF826C", linewidth=2)
    ax.set_title("Weekly XP Rhythm", color="#4F6F52")
    ax.set_facecolor("#FAF6EE")
    fig.patch.set_facecolor("#FAF6EE")
    for spine in ax.spines.values():
        spine.set_color("#4F6F52")
    return fig


def _plot_decay(memory_strength: float):
    fig = Figure(figsize=(6.2, 3.0))
    ax = fig.subplots()
    days = list(range(15))
    values = [calculate_retention_decay(float(day), memory_strength) for day in days]
    ax.plot(days, values, color="#DF826C", linewidth=2)
    ax.fill_between(days, values, color="#E2ECC8", alpha=0.8)
    ax.set_ylim(0, 1.05)
    ax.set_title("Ebbinghaus Forgetting Curve", color="#4F6F52")
    ax.set_xlabel("Elapsed days", color="#4F6F52")
    ax.set_ylabel("Retrievability", color="#4F6F52")
    ax.set_facecolor("#FAF6EE")
    fig.patch.set_facecolor("#FAF6EE")
    return fig


def _flashcard_view(state: dict, active_topic: str = None) -> tuple[str, str]:
    if active_topic is None:
        import src.framework
        active_topic = src.framework.CURRENT_ACTIVE_TOPIC
        
    topic_flashcards = FLASHCARDS_MAP.get(active_topic, FLASHCARDS_MAP["Python Programming"])
    fc_state = state["flashcards"]
    idx = fc_state["index"] % len(topic_flashcards)
    front, back = topic_flashcards[idx]
    mastered = len([i for i in fc_state["mastered"] if i < len(topic_flashcards)])
    progress = int(mastered / len(topic_flashcards) * 100)
    card_text = back if fc_state["show_back"] else front
    side = "Back" if fc_state["show_back"] else "Front"
    card_class = "flashcard-back" if fc_state["show_back"] else "flashcard-front"
    html = f"""
    <div class="flashcard-container">
        <div class="flashcard {card_class}">
            <div class="flashcard-label">Flashcard {idx + 1}/{len(topic_flashcards)} [{side}]</div>
            <div class="flashcard-content">{card_text}</div>
            <div class="flashcard-hint">👆 Click Flip to reveal answer</div>
        </div>
    </div>
    """
    return html, f"📊 Progress: {progress}% ({mastered}/{len(topic_flashcards)} mastered)"


def _dragon_html(profile: dict, active_topic: str = None) -> str:
    if active_topic is None:
        import src.framework
        active_topic = src.framework.CURRENT_ACTIVE_TOPIC
        
    topic_keys = list(TOPIC_PROMPTS.keys())
    try:
        idx = topic_keys.index(active_topic) % len(DRAGON_CLAIMS)
    except ValueError:
        idx = (profile.get("dragon_turn", 1) - 1) % len(DRAGON_CLAIMS)
    claim = DRAGON_CLAIMS[idx]
    
    dragon_hp = max(profile.get("dragon_hp", 260), 0)
    player_hp = max(profile.get("player_hp", 200), 0)
    dragon_pct = int(dragon_hp / 260 * 100)
    player_pct = int(player_hp / 200 * 100)
    return f"""
    <div class="cozy-card" style="border-color:#A94442;">
      <h4 style="margin:0 0 8px 0;color:#A94442;">🐉 Misinformation Dragon</h4>
      <div><b>Dragon HP:</b> {dragon_hp}</div>
      <progress value="{dragon_pct}" max="100" style="width:100%;height:20px;"></progress>
      <div style="margin-top:8px;"><b>Your HP:</b> {player_hp}</div>
      <progress value="{player_pct}" max="100" style="width:100%;height:20px;"></progress>
      <div style="margin-top:12px;"><b>Deceptive Claim:</b> {claim}</div>
    </div>
    """


def _trophies_html(badges: list[str]) -> str:
    cards = ["<div style='display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px;'>"]
    unlocked = set(badges)
    for trophy in TROPHIES:
        color = "#DF826C" if trophy in unlocked else "#4F6F52"
        opacity = "1" if trophy in unlocked else "0.6"
        cards.append(
            f"<div class='cozy-card' style='border-color:{color};opacity:{opacity};text-align:center;'>"
            f"<div style='font-size:24px;'>🏆</div><div><b>{trophy}</b></div></div>"
        )
    cards.append("</div>")
    return "".join(cards)


def _dashboard_md(profile: dict) -> str:
    topic_times = profile.get("topic_times", {topic: 1.0 for topic in TOPIC_PROMPTS})
    entropy = calculate_study_diversity(topic_times)
    label = "Balanced"
    if entropy < 0.85:
        label = "Specialist"
    elif entropy > 1.05:
        label = "Generalist"
    return (
        f"### Welcome, `{profile.get('learner_id', 'learner')}`\n"
        f"- 🔥 Streak: **{profile.get('streak', 1)}** days\n"
        f"- ⭐ XP: **{profile.get('xp', 0)}**\n"
        f"- 🧠 Shannon Entropy: **{entropy:.3f}** (**{label}**)"
    )


def get_main_topic_for_subtopic(subtopic: str) -> str:
    for main, subs in SUBTOPIC_MAP.items():
        if subtopic in subs:
            return main
    import src.framework
    return src.framework.CURRENT_ACTIVE_TOPIC


async def initialize_dashboard(learner_id: str):
    safe_learner_id = learner_id.strip() or "default_learner"
    state = _new_ui_state(safe_learner_id)
    profile = state["profile"]
    topic_times = profile.get("topic_times", {topic: 1.0 for topic in TOPIC_PROMPTS})
    entropy = calculate_study_diversity(topic_times)
    profile["entropy_history"].append(round(entropy, 3))
    _save_profile(profile)
    _record_logs(state, f"Orchestrator: Dashboard initialized for learner_id={safe_learner_id}")
    
    import src.framework
    active_topic = src.framework.CURRENT_ACTIVE_TOPIC
    
    state["peer_chat"] = (
        f"Sora: Welcome back! Nice rhythm this week. Keep up the great work in {active_topic}.\n"
        "Ben: We can tighten your weak concepts. Let's do some quizzes to review.\n"
        "Luna: Alternate retrieval and application for stronger transfer of concepts."
    )
    flash_html, flash_progress = _flashcard_view(state, active_topic)
    return (
        state,
        _dashboard_md(profile),
        _streak_ring_html(profile.get("streak", 1)),
        _plot_weekly_progress(profile.get("weekly_xp", [0] * 7)),
        _plot_entropy(topic_times),
        _peer_bubble_html(state["peer_chat"]),
        flash_html,
        flash_progress,
        _plot_decay(profile.get("memory_strength", 2.0)),
        _dragon_html(profile, active_topic),
        _trophies_html(profile.get("badges", [])),
        "\n".join(state["telemetry"]),
        "\n".join(state["mcp_logs"]),
    )


async def refresh_peer_chat(state: dict):
    profile = state["profile"]
    topic_times = profile.get("topic_times", {topic: 1.0 for topic in TOPIC_PROMPTS})
    entropy = calculate_study_diversity(topic_times)
    total = float(sum(float(v) for v in topic_times.values()))
    denominator = total if total > 0 else 1e-6
    hhi_like = sum((float(v) / denominator) ** 2 for v in topic_times.values())
    _record_logs(state, "Orchestrator: Requesting peer-network hints.", {"method": "peer_network.generate_chat"})
    peer_text = await peer_network_agent.generate_chat(profile, hhi_like * 10000, "balanced", {"entropy": entropy})
    state["peer_chat"] = peer_text
    _record_logs(state, "Peer network finished hint synthesis.", response=peer_text)
    return state, _peer_bubble_html(peer_text), "\n".join(state["telemetry"]), "\n".join(state["mcp_logs"])


async def fetch_grounded_notes(topic: str, state: dict):
    profile = state["profile"]
    import src.framework
    src.framework.CURRENT_ACTIVE_TOPIC = topic
    
    if not state.get("search_seeded"):
        indexed_count = ensure_search_documents_indexed()
        _record_logs(state, "FoundryIQ: ensured index documents.", {"method": "search.seed", "documents": indexed_count})
        state["search_seeded"] = True
    prompt = (
        "Return a concise cheat sheet grounded in Azure AI Search context. "
        f"Topic: {TOPIC_PROMPTS.get(topic, topic)}. Include definitions, formula, pitfalls."
    )
    _record_logs(state, "FoundryIQ: Querying Azure Search index.", {"method": "foundry.search", "topic": topic})
    notes = await run_with_mcp(prompt, learner_id=profile.get("learner_id", "default_learner"))
    topic_times = _safe_topic_times(profile)
    topic_times[topic] = topic_times.get(topic, 1) + 1
    profile["topic_times"] = topic_times
    profile["entropy_history"].append(round(calculate_study_diversity(topic_times), 3))
    _save_profile(profile)
    _record_logs(state, "FoundryIQ: Grounded notes received.", response=notes)
    updated_topic_times = _safe_topic_times(profile)
    
    # Reset flashcards index and show_back, but keep mastered list intact or reset it
    state["flashcards"]["index"] = 0
    state["flashcards"]["show_back"] = False
    state["flashcards"]["mastered"] = []
    
    # Generate new flashcard view
    flash_html, flash_progress = _flashcard_view(state, topic)
    
    return (
        state,
        notes,
        _dashboard_md(profile),
        _plot_entropy(updated_topic_times),
        _plot_weekly_progress(profile.get("weekly_xp", [0, 0, 0, 0, 0, 0, 0])),
        _plot_decay(profile.get("memory_strength", 2.0)),
        flash_html,
        flash_progress,
        "\n".join(state["telemetry"]),
        "\n".join(state["mcp_logs"]),
    )


async def flash_flip(state: dict):
    state["flashcards"]["show_back"] = not state["flashcards"]["show_back"]
    import src.framework
    card_html, progress = _flashcard_view(state, src.framework.CURRENT_ACTIVE_TOPIC)
    return state, card_html, progress


async def flash_next(state: dict):
    import src.framework
    active_topic = src.framework.CURRENT_ACTIVE_TOPIC
    topic_flashcards = FLASHCARDS_MAP.get(active_topic, FLASHCARDS_MAP["Python Programming"])
    state["flashcards"]["index"] = (state["flashcards"]["index"] + 1) % len(topic_flashcards)
    state["flashcards"]["show_back"] = False
    card_html, progress = _flashcard_view(state, active_topic)
    return state, card_html, progress


async def flash_mastered(state: dict):
    idx = state["flashcards"]["index"]
    import src.framework
    active_topic = src.framework.CURRENT_ACTIVE_TOPIC
    topic_flashcards = FLASHCARDS_MAP.get(active_topic, FLASHCARDS_MAP["Python Programming"])
    idx = idx % len(topic_flashcards)
    if idx not in state["flashcards"]["mastered"]:
        state["flashcards"]["mastered"].append(idx)
    card_html, progress = _flashcard_view(state, active_topic)
    return state, card_html, progress


async def load_quiz(topic: str, state: dict):
    import src.framework
    src.framework.CURRENT_ACTIVE_TOPIC = topic
    if topic not in QUIZ_BANK:
        return state, gr.update(choices=[], value=None), f"⚠️ **Quiz not available for {topic} yet.** Please select another topic.", gr.update(visible=True), gr.update(visible=True), ""
    state["quiz_cursor"][topic] = 0
    question = QUIZ_BANK[topic][0]
    return state, gr.update(choices=question["options"], value=None), f"**Question 1/{len(QUIZ_BANK[topic])}:** {question['q']}", gr.update(visible=True), gr.update(visible=True), ""


async def grade_quiz(topic: str, selected: str, state: dict):
    profile = state["profile"]
    import src.framework
    src.framework.CURRENT_ACTIVE_TOPIC = topic
    
    if topic not in QUIZ_BANK:
        return (
            state,
            f"⚠️ **Quiz not available for {topic}.**",
            _trophies_html(profile.get("badges", [])),
            gr.update(choices=[], value=None),
            _dashboard_md(profile),
            _plot_entropy(_safe_topic_times(profile)),
            _plot_weekly_progress(profile.get("weekly_xp", [0, 0, 0, 0, 0, 0, 0])),
            gr.update(visible=True),
            gr.update(visible=True),
        )
        
    if not selected:
        return (
            state,
            "⚠️ **Please select an answer first.**",
            _trophies_html(profile.get("badges", [])),
            gr.update(),
            _dashboard_md(profile),
            _plot_entropy(_safe_topic_times(profile)),
            _plot_weekly_progress(profile.get("weekly_xp", [0, 0, 0, 0, 0, 0, 0])),
            gr.update(visible=True),
            gr.update(visible=True),
        )
        
    topic_cursor = state["quiz_cursor"].get(topic, 0)
    question = QUIZ_BANK[topic][topic_cursor % len(QUIZ_BANK[topic])]
    expected = question["answer"]
    explanation = question.get("explanation", "No explanation available.")
    
    if selected == expected:
        profile["xp"] = profile.get("xp", 0) + 50
        profile["weekly_xp"][-1] = profile["weekly_xp"][-1] + 50
        if "First Quest" not in profile["badges"]:
            profile["badges"].append("First Quest")
        msg = f"✅ **Correct! +50 XP**\n\n**Explanation:** {explanation}"
    else:
        profile.setdefault("quiz_mistakes", []).append({"topic": topic, "selected": selected, "correct": expected})
        msg = f"❌ **Not quite.** Correct answer: **{expected}**\n\n**Explanation:** {explanation}"
        
    topic_times = _safe_topic_times(profile)
    topic_times[topic] = topic_times.get(topic, 1.0) + 1.0
    profile["topic_times"] = topic_times
    profile["entropy_history"].append(round(calculate_study_diversity(topic_times), 3))
    _save_profile(profile)
    
    return (
        state,
        msg,
        _trophies_html(profile.get("badges", [])),
        gr.update(value=selected),
        _dashboard_md(profile),
        _plot_entropy(topic_times),
        _plot_weekly_progress(profile.get("weekly_xp", [0, 0, 0, 0, 0, 0, 0])),
        gr.update(visible=True),
        gr.update(visible=True),
    )


async def next_quiz_question(topic: str, state: dict):
    if topic not in QUIZ_BANK:
        return (
            state,
            f"⚠️ **Quiz not available for {topic}.**",
            gr.update(choices=[], value=None),
            "",
            gr.update(visible=True),
            gr.update(visible=True),
        )
    
    topic_cursor = (state["quiz_cursor"].get(topic, 0) + 1) % len(QUIZ_BANK[topic])
    state["quiz_cursor"][topic] = topic_cursor
    
    question = QUIZ_BANK[topic][topic_cursor]
    return (
        state,
        f"**Question {topic_cursor + 1}/{len(QUIZ_BANK[topic])}:** {question['q']}",
        gr.update(choices=question["options"], value=None),
        "",
        gr.update(visible=True),
        gr.update(visible=True),
    )


async def run_debate(subtopic: str, state: dict):
    profile = state["profile"]
    main_topic = get_main_topic_for_subtopic(subtopic)
    import src.framework
    src.framework.CURRENT_ACTIVE_TOPIC = main_topic
    
    prompt = f"Create a short debate between Dr. Analogy (🎩) and The Strict Compiler (🤖) on the subtopic: '{subtopic}' under the main topic: '{main_topic}'."
    _record_logs(state, "Debate Arena: generating dialogue.", {"method": "debate.generate", "topic": main_topic, "subtopic": subtopic})
    response = await run_with_mcp(prompt, learner_id=profile.get("learner_id", "default_learner"))
    if "Debate Sage" not in profile["badges"]:
        profile["badges"].append("Debate Sage")
        _save_profile(profile)
    _record_logs(state, "Debate Arena: dialogue completed.", response=response)
    return state, response, _trophies_html(profile.get("badges", [])), "\n".join(state["telemetry"]), "\n".join(state["mcp_logs"])


def _cauldron_wait_html() -> str:
    return """
    <div class="cozy-card" style="text-align:center;">
      <div style="font-size:40px;">🧪</div>
      <div style="font-weight:bold;">Cauldron bubbling...</div>
      <div style="display:flex;justify-content:center;gap:6px;margin-top:10px;">
        <span style="width:10px;height:10px;background:#DF826C;border-radius:50%;display:inline-block;animation: bounce 1s infinite;"></span>
        <span style="width:10px;height:10px;background:#DF826C;border-radius:50%;display:inline-block;animation: bounce 1s infinite .2s;"></span>
        <span style="width:10px;height:10px;background:#DF826C;border-radius:50%;display:inline-block;animation: bounce 1s infinite .4s;"></span>
      </div>
    </div>
    """


async def brew_analogy(concept: str, metaphor: str, state_or_custom: any, state: dict = None):
    if state is None:
        actual_state = state_or_custom
        actual_metaphor = metaphor
    else:
        actual_state = state
        actual_metaphor = metaphor
        if metaphor == "Custom (enter your own)":
            custom_val = state_or_custom.strip() if isinstance(state_or_custom, str) else ""
            if not custom_val:
                profile = actual_state["profile"]
                cauldron_md = "⚠️ **Warning:** Please enter your custom metaphor style."
                gr.Warning("Please enter your custom metaphor style!")
                return actual_state, cauldron_md, actual_metaphor, _trophies_html(profile.get("badges", [])), "\n".join(actual_state["telemetry"]), "\n".join(actual_state["mcp_logs"])
            actual_metaphor = custom_val
        else:
            actual_metaphor = metaphor

    profile = actual_state["profile"]
    import src.framework
    active_topic = src.framework.CURRENT_ACTIVE_TOPIC
    
    concept_clean = concept.strip()
    if not concept_clean:
        cauldron_md = "⚠️ **Warning:** Please enter a technical concept."
        gr.Warning("Please enter a technical concept!")
        return actual_state, cauldron_md, actual_metaphor, _trophies_html(profile.get("badges", [])), "\n".join(actual_state["telemetry"]), "\n".join(actual_state["mcp_logs"])
        
    _record_logs(actual_state, f"Concept Alchemist: validating concept '{concept_clean}' matches topic '{active_topic}'.")
    
    # 1. Local/cloud grounding search check
    from src.grounding import grounding
    search_results = grounding.search(concept_clean, limit=5, topic=active_topic)
    
    # Check if concept is directly in subtopics or grounding context
    is_valid = False
    concept_lower = concept_clean.lower()
    
    # Check subtopics
    subtopics = SUBTOPIC_MAP.get(active_topic, [])
    for subtopic in subtopics:
        subtopic_lower = subtopic.lower()
        if concept_lower in subtopic_lower or subtopic_lower in concept_lower:
            is_valid = True
            break
        # Check parentheses e.g. "EUMR" in "EU Merger Regulation (EUMR)"
        subtopic_acronyms = re.findall(r'\((.*?)\)', subtopic_lower)
        if any(concept_lower == ac.strip() for ac in subtopic_acronyms):
            is_valid = True
            break
            
    # Check grounding context
    if not is_valid and search_results:
        for r in search_results:
            text = r.get("text", "").lower()
            section = r.get("section", "").lower()
            if concept_lower in text or concept_lower in section:
                is_valid = True
                break
                
    # 2. Build context and ask LLM checker via MCP to validate the concept
    validation = "YES"
    if not is_valid:
        context_str = ""
        if search_results:
            context_str = "\n".join([f"Source: {r.get('section', 'Unknown')}\nContent: {r.get('text', '')}" for r in search_results])
        
        val_prompt = (
            f"Check if the technical concept '{concept_clean}' belongs to or is related to the topic '{active_topic}'. "
            f"Grounding context:\n{context_str}\n\n"
            "Reply with exactly 'YES' if it is related/relevant to the topic (even as a subtopic, programming term, or related concept in compliance/cloud/cognitive science). "
            "Reply with exactly 'NO' followed by a short 1-sentence warning/explanation if it is completely unrelated to the topic."
        )
        try:
            validation = await run_with_mcp(val_prompt, learner_id=profile.get("learner_id", "default_learner"))
        except Exception as e:
            if is_rate_limit(e):
                retries = 5
                backoff = 1.0
                for attempt in range(retries):
                    try:
                        response = mistral_client.chat.complete(
                            model="mistral-large-latest",
                            messages=[{"role": "user", "content": val_prompt}]
                        )
                        validation = response.choices[0].message.content
                        break
                    except Exception as mistral_err:
                        if attempt == retries - 1:
                            raise mistral_err
                        time.sleep(backoff)
                        backoff *= 2
            else:
                validation = "YES"
                _record_logs(actual_state, f"Concept Alchemist: validation fallback used after MCP error: {e}")
    
    warning_prefix = ""
    if validation.strip().upper().startswith("NO"):
        explanation = validation.strip()[2:].strip(" -:,")
        warning_prefix = f"⚠️ **Warning:** The concept '{concept_clean}' seems unrelated to '{active_topic}'. {explanation}\n\n"
        gr.Warning(f"Warning: Concept '{concept_clean}' may not match topic '{active_topic}'!")
        _record_logs(actual_state, f"Concept Alchemist: Concept '{concept_clean}' is unrelated to topic '{active_topic}'.")
    else:
        _record_logs(actual_state, f"Concept Alchemist: Concept '{concept_clean}' validated successfully for topic '{active_topic}'.")
        
    _record_logs(actual_state, "Concept Alchemist: brewing analogy.", {"method": "alchemist.evaluate", "concept": concept_clean, "metaphor": actual_metaphor})
    result = ""
    try:
        result = await alchemist_agent.evaluate_pairing(concept_clean, actual_metaphor, learner_id=profile.get("learner_id", "default_learner"))
    except Exception as e:
        if is_rate_limit(e):
            eval_prompt = (
                "You are The Concept Alchemist. Evaluate the conceptual analogy quality from 1 to 10. "
                "Use Azure AI Search grounding through context providers and include brief reasoning. "
                f"Concept: {concept_clean}. Metaphor: {actual_metaphor}."
            )
            retries = 5
            backoff = 1.0
            for attempt in range(retries):
                try:
                    response = mistral_client.chat.complete(
                        model="mistral-large-latest",
                        messages=[{"role": "user", "content": eval_prompt}]
                    )
                    result = response.choices[0].message.content
                    break
                except Exception as mistral_err:
                    if attempt == retries - 1:
                        raise mistral_err
                    time.sleep(backoff)
                    backoff *= 2
        else:
            result = (
                "Fallback analogy generated (grounded evaluator unavailable).\n\n"
                f"Think of **{concept_clean}** like **{actual_metaphor}**: map each technical part to a familiar part of the metaphor, "
                "then test where the mapping breaks to understand limits of the analogy."
            )
            _record_logs(actual_state, f"Concept Alchemist: evaluation fallback used after MCP error: {e}")
            
    if not result:
        result = (
            "Fallback analogy generated.\n\n"
            f"Think of **{concept_clean}** like **{actual_metaphor}** and map each system part to a concrete everyday role."
        )

    if "9" in result or "10" in result:
        if "Perfectionist" not in profile["badges"]:
            profile["badges"].append("Perfectionist")
            _save_profile(profile)
    _record_logs(actual_state, "Concept Alchemist: elixir generated.", response=result)
    
    cauldron_md = (
        f"{warning_prefix}### ✨ Analogy Elixir\n"
        f"{result}"
    )
    return actual_state, cauldron_md, actual_metaphor, _trophies_html(profile.get("badges", [])), "\n".join(actual_state["telemetry"]), "\n".join(actual_state["mcp_logs"])


async def show_cauldron_loading():
    return _cauldron_wait_html()


def toggle_custom_metaphor(metaphor: str):
    if metaphor == "Custom (enter your own)":
        return gr.update(visible=True)
    else:
        return gr.update(visible=False)


async def dragon_turn(counter_argument: str, state: dict):
    profile = state["profile"]
    import src.framework
    active_topic = src.framework.CURRENT_ACTIVE_TOPIC
    
    # Map active topic to claim index
    topic_keys = list(TOPIC_PROMPTS.keys())
    try:
        idx = topic_keys.index(active_topic) % len(DRAGON_CLAIMS)
    except ValueError:
        idx = (profile.get("dragon_turn", 1) - 1) % len(DRAGON_CLAIMS)
    claim = DRAGON_CLAIMS[idx]
    
    prompt = (
        "Fact-check and rebut this misinformation using grounded evidence from Azure AI Search context. "
        f"Claim: {claim}\nCounter: {counter_argument}"
    )
    _record_logs(state, "Dragon Boss Fight: validating rebuttal.", {"method": "dragon.turn", "claim": claim})
    verdict = await run_with_mcp(prompt, learner_id=profile.get("learner_id", "default_learner"))
    grounding_hits = sum(1 for token in ["base case", "HGB", "GAAP", "circuit breaker", "cache"] if token in verdict.lower())
    damage = calculate_boss_damage(1 if grounding_hits else 0, 1, grounding_hits, True)
    retaliation = calculate_dragon_attack(profile.get("dragon_turn", 1), user_shield=0)
    profile["dragon_hp"] = max(profile.get("dragon_hp", 260) - damage, 0)
    profile["player_hp"] = max(profile.get("player_hp", 200) - retaliation, 0)
    profile["dragon_turn"] = profile.get("dragon_turn", 1) + 1
    referee = await dragon_battle_agent.execute_turn("counter", counter_argument, learner_id=profile.get("learner_id", "default_learner"))
    if profile["dragon_hp"] <= 0 and "AI Tamer" not in profile["badges"]:
        profile["badges"].append("AI Tamer")
    _save_profile(profile)
    combat_log = (
        f"**Turn Result**\n- You dealt **{damage}** damage\n- Dragon dealt **{retaliation}** damage\n"
        f"- Referee: {referee.get('log', 'Battle judged')}\n\n{verdict}"
    )
    _record_logs(state, "Dragon Boss Fight: turn resolved.", response=combat_log)
    return state, _dragon_html(profile, active_topic), combat_log, _trophies_html(profile.get("badges", [])), "\n".join(state["telemetry"]), "\n".join(state["mcp_logs"])


async def critique_essay(subtopic: str, essay: str, state: dict):
    profile = state["profile"]
    main_topic = get_main_topic_for_subtopic(subtopic)
    import src.framework
    src.framework.CURRENT_ACTIVE_TOPIC = main_topic
    
    prompt = (
        "Step A factual compliance audit, Step B supportive encouragement with 3 progressive hints. "
        f"Strictly evaluate the student's answer for the subtopic: '{subtopic}' under the main topic: '{main_topic}'. "
        f"Student answer: {essay}"
    )
    _record_logs(state, "Critique Sandbox: starting evaluation.", {"method": "critique.grade", "chars": len(essay)})
    response = await run_with_mcp(prompt, learner_id=profile.get("learner_id", "default_learner"))
    score = min(10, max(1, math.ceil(min(len(essay), 1200) / 140)))
    if score >= 9 and "Perfectionist" not in profile["badges"]:
        profile["badges"].append("Perfectionist")
        _save_profile(profile)
    topic_times = _safe_topic_times(profile)
    # Update XP for completing essay
    profile["xp"] = profile.get("xp", 0) + 30
    profile["weekly_xp"][-1] = profile["weekly_xp"][-1] + 30
    topic_times[main_topic] = topic_times.get(main_topic, 1) + 1
    profile["topic_times"] = topic_times
    profile["entropy_history"].append(round(calculate_study_diversity(topic_times), 3))
    _save_profile(profile)
    return (
        state,
        f"### Score: {score}/10 (+30 XP)\n\n{response}",
        _dashboard_md(profile),
        _plot_entropy(topic_times),
        _trophies_html(profile.get("badges", [])),
        "\n".join(state["telemetry"]),
        "\n".join(state["mcp_logs"]),
    )


async def build_curriculum_plan(state: dict):
    profile = state["profile"]
    import src.framework
    active_topic = src.framework.CURRENT_ACTIVE_TOPIC
    all_mistakes = profile.get("quiz_mistakes", [])
    
    # Filter mistakes for active topic to prevent cross-topic mixing
    mistakes = [m for m in all_mistakes if m.get("topic") == active_topic][-8:]
    
    if not mistakes:
        plan_markdown = (
            f"### 🧭 Cognitive Remediation Path\n"
            f"- No recent quiz mistakes for **{active_topic}** yet. Complete quiz questions in this topic to unlock a personalized plan."
        )
        _record_logs(state, f"Curriculum Architect: no mistakes available for {active_topic}.")
        return state, plan_markdown, "\n".join(state["telemetry"]), "\n".join(state["mcp_logs"])
    
    # Format mistakes for the prompt with specific wrong/correct info
    mistake_details = "\n".join([f"- Q: {m.get('topic', 'Unknown')} | Your answer: {m.get('selected', 'N/A')} | Correct: {m.get('correct', 'N/A')}" for m in mistakes])
    prompt = f"Build a 3-step cognitive remediation path targeting these specific wrong answers in the topic '{active_topic}':\n{mistake_details}\n\nFor each step, explain WHY the wrong answer is incorrect and provide a focused exercise to address the misconception."
    _record_logs(state, "Curriculum Architect: building path.", {"method": "curriculum.plan", "mistake_count": len(mistakes)})
    response = await run_with_mcp(prompt, learner_id=profile.get("learner_id", "default_learner"))
    
    plan_markdown = (
        f"### 🧭 Cognitive Remediation Path\n"
        f"#### Targeting {len(mistakes)} recent mistakes in **{active_topic}**:\n"
        f"```text\n{mistake_details}\n```\n\n"
        f"#### Remediation Plan:\n"
        f"{response}"
    )
    _record_logs(state, "Curriculum Architect: path generated.", response=response)
    return state, plan_markdown, "\n".join(state["telemetry"]), "\n".join(state["mcp_logs"])


def handle_topic_change(topic: str, state: dict):
    import src.framework
    src.framework.CURRENT_ACTIVE_TOPIC = topic
    
    # Reset flashcards index and show_back, but keep mastered list intact or reset it
    state["flashcards"]["index"] = 0
    state["flashcards"]["show_back"] = False
    state["flashcards"]["mastered"] = []
    
    # Get new subtopics
    subtopics = _get_subtopics(topic)
    sub_update = gr.update(choices=subtopics, value=subtopics[0])
    
    # Generate new flashcard view
    flash_html, flash_progress = _flashcard_view(state, topic)
    
    # Update dragon view too
    dragon_html = _dragon_html(state["profile"], topic)
    
    return state, sub_update, sub_update, flash_html, flash_progress, dragon_html


async def refresh_telemetry(state: dict):
    return "\n".join(state["telemetry"]), "\n".join(state["mcp_logs"])


def create_app() -> gr.Blocks:
    theme = gr.themes.Soft()
    css = """
    /* Cozy Cabin Colors: Cream (#FAF6EE), Sage (#E2ECC8), Terracotta (#DF826C), Pine (#4F6F52) */
    body, .gradio-container {
        background-color: #FAF6EE !important;
        font-family: 'Quicksand', 'Nunito', sans-serif !important;
    }
    .cozy-card {
        background-color: #FAF6EE !important;
        border: 2px solid #4F6F52 !important;
        border-radius: 16px !important;
        padding: 20px !important;
        box-shadow: 4px 4px 0px 0px #4F6F52 !important;
        margin-bottom: 15px !important;
    }
    .cozy-btn {
        background-color: #E2ECC8 !important;
        color: #4F6F52 !important;
        border: 2px solid #4F6F52 !important;
        border-radius: 12px !important;
        box-shadow: 2px 2px 0px 0px #4F6F52 !important;
        font-weight: bold !important;
        transition: all 0.2s ease;
        width: fit-content !important;
        min-width: max-content !important;
        align-self: flex-start !important;
    }
    .cozy-btn:hover {
        transform: translate(-1px, -1px);
        box-shadow: 3px 3px 0px 0px #4F6F52 !important;
    }
    .active-badge {
        background-color: #DF826C !important;
        color: white !important;
        border: 2px solid #4F6F52 !important;
        border-radius: 20px !important;
        padding: 4px 12px !important;
        font-weight: bold !important;
        box-shadow: 2px 2px 0px 0px #4F6F52 !important;
    }
    /* Speech Bubbles for Sora, Ben, Luna */
    .bubble-left {
        background-color: #FAF6EE;
        border: 2px solid #4F6F52;
        border-radius: 12px 12px 12px 0px;
        padding: 10px;
        margin: 8px 0;
        box-shadow: 2px 2px 0px 0px #4F6F52;
    }
    .bubble-right {
        background-color: #E2ECC8;
        border: 2px solid #4F6F52;
        border-radius: 12px 12px 0px 12px;
        padding: 10px;
        margin: 8px 0;
        box-shadow: 2px 2px 0px 0px #4F6F52;
    }
    .gradio-container * { color: #4F6F52 !important; }
    @keyframes bounce { 0%, 80%, 100% {transform: translateY(0);} 40% {transform: translateY(-8px);} }
    /* Flashcard Styling - Real Card Look */
    .flashcard-container {
        perspective: 1000px;
        margin: 20px auto;
        max-width: 500px;
    }
    .flashcard {
        background-color: #FAF6EE !important;
        border: 3px solid #4F6F52 !important;
        border-radius: 16px !important;
        padding: 30px !important;
        box-shadow: 6px 6px 0px 0px #4F6F52 !important;
        min-height: 220px !important;
        display: flex !important;
        flex-direction: column !important;
        justify-content: center !important;
        align-items: center !important;
        text-align: center !important;
        transition: transform 0.3s ease;
        cursor: pointer;
    }
    .flashcard:hover {
        transform: translate(-2px, -2px);
        box-shadow: 8px 8px 0px 0px #4F6F52 !important;
    }
    .flashcard-front {
        background: linear-gradient(135deg, #FAF6EE 0%, #E2ECC8 100%);
    }
    .flashcard-back {
        background: linear-gradient(135deg, #E2ECC8 0%, #FAF6EE 100%);
    }
    .flashcard-label {
        font-size: 16px !important;
        font-weight: bold !important;
        color: #4F6F52 !important;
        margin-bottom: 15px !important;
    }
    .flashcard-content {
        font-size: 18px !important;
        line-height: 1.6 !important;
        color: #4F6F52 !important;
    }
    .flashcard-hint {
        font-size: 12px !important;
        color: #DF826C !important;
        margin-top: 15px !important;
        font-style: italic !important;
    }
    /* Collapsible content areas */
    .cozy-content-box {
        max-height: 400px;
        overflow-y: auto;
        border: 2px solid #4F6F52;
        border-radius: 12px;
        padding: 15px;
        background: #FAF6EE;
        margin-bottom: 15px;
    }
    /* Centered content container */
    .content-container {
        max-width: 900px;
        margin: 0 auto;
    }
    /* Card styling for grouped elements */
    .cozy-panel {
        background: #FAF6EE;
        border: 2px solid #4F6F52;
        border-radius: 12px;
        padding: 15px;
        margin-bottom: 15px;
    }
    /* Markdown text styling */
    .cozy-content-box p {
        margin-bottom: 1em !important;
        line-height: 1.6 !important;
    }
    .cozy-content-box h1, .cozy-content-box h2, .cozy-content-box h3, .cozy-content-box h4 {
        color: #4F6F52 !important;
        margin-top: 1em !important;
        margin-bottom: 0.5em !important;
        font-weight: bold !important;
    }
    .cozy-content-box ul, .cozy-content-box ol {
        margin-left: 20px !important;
        margin-bottom: 1em !important;
    }
    .cozy-content-box li {
        margin-bottom: 0.5em !important;
    }
    .cozy-content-box code {
        background-color: #E2ECC8 !important;
        padding: 2px 6px !important;
        border-radius: 4px !important;
        font-family: monospace !important;
    }
    .cozy-content-box pre {
        background-color: #FAF6EE !important;
        border: 1px solid #4F6F52 !important;
        border-radius: 8px !important;
        padding: 10px !important;
        overflow-x: auto !important;
    }
    """

    major_version = int(gr.__version__.split(".")[0])
    blocks_kwargs = {"title": "The Cozy Lofi Study Cabin", "css": css, "theme": theme}
    if major_version >= 6:
        # Gradio 6+ uses fill_height and different layout defaults
        blocks_kwargs["fill_height"] = True

    with gr.Blocks(**blocks_kwargs) as demo:
        gr.Markdown("### 🌿 The Cozy Lofi Study Cabin\n*Your peaceful, agentic workspace for interactive topic learning, retrieval practice, and cognitive self-remediation.*")

        with gr.Row():
            learner_id_in = gr.Textbox(label="Learner ID", value="default_learner", scale=3)
            init_btn = gr.Button("Enter Cabin", elem_classes=["cozy-btn"], scale=1)

        state = gr.State(_new_ui_state("default_learner"))
        dashboard_md = gr.Markdown()

        global_topic_dd = gr.Dropdown(
            choices=list(TOPIC_PROMPTS.keys()),
            value=next(iter(TOPIC_PROMPTS.keys())),
            label="Select topic / Quiz topic / Topic to explain (Universal Topic Selector)",
            info="Select your main study topic. This updates the study plan, flashcards, quizzes, debates, essay critiques, and boss fights dynamically.",
            elem_classes=["cozy-card"],
        )

        with gr.Tabs():
            with gr.Tab("Cozy Lounge"):
                gr.Markdown("### 🛋️ Cozy Lounge\n*Monitor your study metrics, streak progress, topic diversity, and chat with your AI peer tutors.*")
                
                streak_ring = gr.HTML()
                
                with gr.Row():
                    with gr.Column():
                        weekly_plot = gr.Plot()
                    with gr.Column():
                        entropy_plot = gr.Plot()
                
                peers_html = gr.HTML(value=_peer_bubble_html(""))
                with gr.Row():
                    with gr.Column(min_width=250):
                        refresh_peers_btn = gr.Button("Refresh Classmate Dialogue (Synthesize peer-tutor tips for your active profile)", elem_classes=["cozy-btn"])

            with gr.Tab("Study Hub & Lesson Planner"):
                gr.Markdown("### 📚 Study Hub & Lesson Planner\n*Retrieve grounded reference materials, view study scheduler, and review interactive flashcards.*")
                with gr.Row():
                    with gr.Column(scale=3):
                        topic_dd = global_topic_dd
                # Center the Fetch Grounded Notes button
                with gr.Row():
                    with gr.Column(min_width=250):
                        fetch_notes_btn = gr.Button("📚 Fetch Grounded Notes (Retrieve cloud-stored study facts from Foundry IQ)", elem_classes=["cozy-btn"], size="lg")
                grounded_notes = gr.Markdown(elem_classes=["cozy-content-box"])
                with gr.Row():
                    with gr.Column(scale=2):
                        gr.Markdown("#### 🧭 Study Scheduler\n*Displays how your Ebbinghaus Memory Retention decays over time based on your memory strength.*")
                        decay_plot = gr.Plot()
                    with gr.Column(scale=2):
                        gr.Markdown("#### 📇 Flashcards")
                        flash_card = gr.HTML(elem_classes=["flashcard-container"], value=_flashcard_view(_new_ui_state("default_learner"))[0])
                        flash_progress = gr.Markdown()
                        with gr.Row():
                            with gr.Column(min_width=120):
                                flash_flip_btn = gr.Button("Flip", elem_classes=["cozy-btn"])
                            with gr.Column(min_width=120):
                                flash_next_btn = gr.Button("Next", elem_classes=["cozy-btn"])
                            with gr.Column(min_width=150):
                                flash_master_btn = gr.Button("Mark Mastered", elem_classes=["cozy-btn"])

            with gr.Tab("Quiz & Knowledge Check"):
                gr.Markdown("### 🎮 Quiz & Knowledge Check\n*Test your understanding with active retrieval quizzes and challenge the Misinformation Dragon.*")
                
                # LEFT: Quiz + Build Study Plan | RIGHT: Attack Dragon
                with gr.Row():
                    # LEFT COLUMN: Quiz Section + Build Study Plan
                    with gr.Column(scale=2):
                        # Quiz Section
                        gr.Markdown("#### 🎮 Quiz Quest\n*Multiple-choice questions to test your knowledge retention (+50 XP per correct answer).*")
                        gr.Markdown("*Topic is set by the Universal Topic Selector above*")
                        quiz_topic_dd = global_topic_dd
                        with gr.Row():
                            with gr.Column(min_width=250):
                                load_quiz_btn = gr.Button("Load Quiz (Generate questions for your selected topic)", elem_classes=["cozy-btn"])
                        quiz_question = gr.Markdown()
                        quiz_options = gr.Radio(choices=[], label="Select Answer", elem_classes=["cozy-card"])
                        with gr.Row(equal_height=True):
                            with gr.Column(min_width=150):
                                submit_quiz_btn = gr.Button("Submit Answer", elem_classes=["cozy-btn"], visible=True)
                            with gr.Column(min_width=150):
                                next_quiz_btn = gr.Button("Next Question", elem_classes=["cozy-btn"], visible=True)
                        quiz_feedback = gr.Markdown(elem_classes=["cozy-content-box"])
                        
                        # Build Study Plan (below Quiz, same column)
                        gr.HTML("<hr style='border: 1px dashed #4F6F52; margin: 25px 0;'>")
                        gr.Markdown("### 🧭 Build Study Plan\n*Generate a customized study plan based on your quiz performance and wrong answers.*")
                        with gr.Row():
                            with gr.Column(min_width=250):
                                curriculum_btn = gr.Button("🧭 Build Study Plan (Generate customized lofi study schedule)", elem_classes=["cozy-btn"], size="lg")
                        plan_markdown = gr.Markdown(elem_classes=["cozy-content-box"])
                    
                    # RIGHT COLUMN: Attack Dragon
                    with gr.Column(scale=1):
                        gr.Markdown("#### 🐉 Dragon Boss Fight\n*Battle the Misinformation Dragon by rebutting its deceptive claims using grounded facts from your study.*")
                        dragon_view = gr.HTML(value=_dragon_html(_normalize_profile(load_session("default_learner"))))
                        dragon_input = gr.Textbox(label="Your Counter-Argument", placeholder="Type a factual rebuttal to deal damage to the dragon...", lines=3, elem_classes=["cozy-card"])
                        with gr.Row():
                            with gr.Column(min_width=250):
                                dragon_turn_btn = gr.Button("⚔️ Attack Dragon (Submit your rebuttal to resolve the turn)", elem_classes=["cozy-btn"])
                        combat_log = gr.Markdown(elem_classes=["cozy-content-box"])

            with gr.Tab("Sandbox / Trophy Room"):
                gr.Markdown("### 🧪 Sandbox / Trophy Room\n*Simulate Socratic debates, brew conceptual analogies, write essays for AI critique, and view your achievements.*")
                with gr.Row():
                    with gr.Column(scale=2):
                        gr.Markdown("#### 🎭 Debate Arena\n*Generate a Socratic debate between Dr. Analogy (🎩) and The Strict Compiler (🤖) on a specific subtopic.*")
                        gr.Markdown("*Topic is set by the Universal Topic Selector above*")
                        debate_subtopic_dd = gr.Dropdown(
                            choices=_get_subtopics(list(TOPIC_PROMPTS.keys())[0]),
                            value=_get_subtopics(list(TOPIC_PROMPTS.keys())[0])[0],
                            label="Subtopic to Debate",
                            info="Select a specific subtopic for focused debate",
                            elem_classes=["cozy-card"],
                        )
                        with gr.Row():
                            with gr.Column(min_width=250):
                                run_debate_btn = gr.Button("Start Debate (Simulate the Socratic dialogue)", elem_classes=["cozy-btn"])
                        debate_markdown = gr.Markdown(elem_classes=["cozy-content-box"])
                    with gr.Column(scale=2):
                        gr.Markdown("#### 🧙 Concept Alchemist\n*Brew an analogy mapping a technical concept to a daily metaphor to test your intuition.*")
                        concept_in = gr.Textbox(
                            label="Technical Concept",
                            value="",
                            placeholder="Enter a concept from the active topic (e.g., recursion, OOP, caching, HGB §248) you want to understand...",
                            elem_classes=["cozy-card"]
                        )
                        metaphor_in = gr.Dropdown(
                            choices=[
                                "Cooking & Recipes",
                                "Building & Construction",
                                "Travel & Journey",
                                "Nature & Weather",
                                "Sports & Games",
                                "Music & Art",
                                "Family & Relationships",
                                "Technology & Machines",
                                "Books & Stories",
                                "Custom (enter your own)"
                            ],
                            value="Cooking & Recipes",
                            label="Everyday Metaphor",
                            allow_custom_value=True,
                            elem_classes=["cozy-card"]
                        )
                        custom_metaphor_in = gr.Textbox(
                            label="Custom Metaphor Style",
                            value="",
                            placeholder="Enter your own metaphor style...",
                            visible=False,
                            elem_classes=["cozy-card"]
                        )
                        with gr.Row():
                            with gr.Column(min_width=250):
                                brew_btn = gr.Button("Brew Analogy (Generate and grade your analogy pairing)", elem_classes=["cozy-btn"])
                        cauldron_markdown = gr.Markdown(elem_classes=["cozy-content-box"])
                gr.Markdown("#### ✍️ Critique Sandbox\n*Write a short explanation/essay on a subtopic to receive a factual compliance audit and progressive hints.*")
                gr.Markdown("*Topic is set by the Universal Topic Selector above*")
                with gr.Row():
                    with gr.Column(scale=2):
                        essay_topic_dd = global_topic_dd
                        essay_subtopic_dd = gr.Dropdown(
                            choices=_get_subtopics(list(TOPIC_PROMPTS.keys())[0]),
                            value=_get_subtopics(list(TOPIC_PROMPTS.keys())[0])[0],
                            label="Subtopic to Explain",
                            info="Select a specific subtopic for focused explanation and critique",
                            elem_classes=["cozy-card"],
                        )
                        essay_in = gr.Textbox(label="Your Explanation", lines=6, elem_classes=["cozy-card"])
                        with gr.Row():
                            with gr.Column(min_width=250):
                                critique_btn = gr.Button("Get Critique (Audit your explanation and get feedback)", elem_classes=["cozy-btn"])
                    with gr.Column(scale=2):
                        critique_markdown = gr.Markdown(elem_classes=["cozy-content-box"])
                gr.Markdown("#### 🏆 Trophies\n*Unlock badges as you complete challenges and perfect your understanding.*")
                trophies_html = gr.HTML()

            with gr.Tab("System Telemetry"):
                gr.Markdown("### ⚙️ System Telemetry\n*Examine the real-time reasoning steps of your orchestrator agent and raw MCP server logs.*")
                telemetry_log = gr.Textbox(label="Telemetry Log", lines=15, max_lines=30, elem_classes=["cozy-card"])
                mcp_log = gr.Textbox(label="MCP Logs", lines=15, max_lines=30, elem_classes=["cozy-card"])
                with gr.Row():
                    with gr.Column(min_width=250):
                        refresh_telemetry_btn = gr.Button("Refresh Logs", elem_classes=["cozy-btn"])

        # Event Handlers
        init_btn.click(
            fn=initialize_dashboard,
            inputs=[learner_id_in],
            outputs=[
                state, dashboard_md, streak_ring, weekly_plot, entropy_plot, peers_html,
                flash_card, flash_progress, decay_plot, dragon_view, trophies_html, telemetry_log, mcp_log,
            ],
        )

        refresh_peers_btn.click(
            fn=refresh_peer_chat,
            inputs=[state],
            outputs=[state, peers_html, telemetry_log, mcp_log],
        )

        fetch_notes_btn.click(
            fn=fetch_grounded_notes,
            inputs=[topic_dd, state],
            outputs=[
                state, grounded_notes, dashboard_md, entropy_plot, weekly_plot, decay_plot,
                flash_card, flash_progress,
                telemetry_log, mcp_log
            ],
        )

        curriculum_btn.click(
            fn=build_curriculum_plan,
            inputs=[state],
            outputs=[state, plan_markdown, telemetry_log, mcp_log],
        )

        flash_flip_btn.click(
            fn=flash_flip,
            inputs=[state],
            outputs=[state, flash_card, flash_progress],
        )

        flash_next_btn.click(
            fn=flash_next,
            inputs=[state],
            outputs=[state, flash_card, flash_progress],
        )

        flash_master_btn.click(
            fn=flash_mastered,
            inputs=[state],
            outputs=[state, flash_card, flash_progress],
        )

        load_quiz_btn.click(
            fn=load_quiz,
            inputs=[quiz_topic_dd, state],
            outputs=[state, quiz_options, quiz_question, submit_quiz_btn, next_quiz_btn, quiz_feedback],
        )

        submit_quiz_btn.click(
            fn=grade_quiz,
            inputs=[quiz_topic_dd, quiz_options, state],
            outputs=[
                state, quiz_feedback, trophies_html, quiz_options, dashboard_md, entropy_plot, weekly_plot,
                submit_quiz_btn, next_quiz_btn
            ],
        )

        next_quiz_btn.click(
            fn=next_quiz_question,
            inputs=[quiz_topic_dd, state],
            outputs=[state, quiz_question, quiz_options, quiz_feedback, submit_quiz_btn, next_quiz_btn],
        )

        dragon_turn_btn.click(
            fn=dragon_turn,
            inputs=[dragon_input, state],
            outputs=[state, dragon_view, combat_log, trophies_html, telemetry_log, mcp_log],
        )

        run_debate_btn.click(
            fn=run_debate,
            inputs=[debate_subtopic_dd, state],
            outputs=[state, debate_markdown, trophies_html, telemetry_log, mcp_log],
        )

        brew_btn.click(
            fn=brew_analogy,
            inputs=[concept_in, metaphor_in, custom_metaphor_in, state],
            outputs=[state, cauldron_markdown, metaphor_in, trophies_html, telemetry_log, mcp_log],
        )

        metaphor_in.change(
            fn=toggle_custom_metaphor,
            inputs=[metaphor_in],
            outputs=[custom_metaphor_in],
        )

        critique_btn.click(
            fn=critique_essay,
            inputs=[essay_subtopic_dd, essay_in, state],
            outputs=[state, critique_markdown, dashboard_md, entropy_plot, trophies_html, telemetry_log, mcp_log],
        )

        # Update subtopic dropdowns when main topic changes (via global selector)
        global_topic_dd.change(
            fn=handle_topic_change,
            inputs=[global_topic_dd, state],
            outputs=[state, essay_subtopic_dd, debate_subtopic_dd, flash_card, flash_progress, dragon_view],
        )

        refresh_telemetry_btn.click(
            fn=refresh_telemetry,
            inputs=[state],
            outputs=[telemetry_log, mcp_log],
        )

    return demo


if __name__ == "__main__":
    app = create_app()
    app.launch()
