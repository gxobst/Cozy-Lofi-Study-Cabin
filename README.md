# 🌿 The Cozy Lofi Study Cabin

**Agents League Hackathon Submission** — A cozy, gamified educational dashboard built with **Microsoft Agent Framework**, **Gradio**, **Mistral AI**, and **Azure AI Search (Foundry IQ)**.

![Python 3.10+](https://img.shields.io/badge/Python-3.10+-blue)
![Gradio](https://img.shields.io/badge/Gradio-4.x-orange)
![Agent Framework](https://img.shields.io/badge/Agent_Framework-Microsoft-green)
![Hackathon](https://img.shields.io/badge/Hackathon-Agents%20League-purple)
![License](https://img.shields.io/badge/License-MIT-yellow)

---

## 🎯 Hackathon Overview

**Project:** The Cozy Lofi Study Cabin  
**Category:** Educational AI Agent with Gamification  
**Tech Stack:** Python 3.10+, Microsoft Agent Framework, Gradio, Mistral AI, Azure AI Search  
**Status:** ✅ Complete — All 5 tabs implemented with cloud-based grounding

### Key Innovations

- 🌩️ **Cloud-First Grounding** — Azure AI Search (Foundry IQ) for factual accuracy
- 🎮 **Gamified Learning** — XP, streaks, trophies, and boss battles
- 🧠 **Cognitive Science** — Ebbinghaus forgetting curve, spaced repetition, Shannon entropy
- 🤖 **Multi-Agent System** — Peer tutors, debate agents, dragon boss, concept alchemist
- 💾 **Persistent Memory** — Cross-session learner profiles with MemoryFileStore

---

## ✨ Features by Tab

### Tab 1: 🏠 Cozy Lounge (Dashboard & Classmates)

| Component | Description |
|-----------|-------------|
| **Streak Ring** | Interactive HTML progress tracker for daily study streaks |
| **Weekly XP Plot** | Matplotlib bar chart showing weekly study progress |
| **Shannon Entropy** | Study diversity metric (Generalist >75%, Balanced 50-75%, Specialist <50%) |
| **Peer-Tutor Chat** | AI classmates (Sora 🦊, Ben 🦫, Luna 🦉) discuss your study logs and provide tips |

### Tab 2: 📚 Study Hub & Lesson Planner

| Component | Description |
|-----------|-------------|
| **Topic Selector** | Choose from 5 topics: Python, Cloud Systems, International Compliance, Cognitive Science, Antitrust Metrics |
| **Fetch Grounded Notes** | Retrieve cloud-stored facts from Azure AI Search (Foundry IQ) |
| **Study Scheduler** | Ebbinghaus memory decay plot based on memory strength (S) |
| **Flashcards** | Interactive flip cards with spaced repetition |

### Tab 3: 🎮 Quiz & Knowledge Check

| Component | Description |
|-----------|-------------|
| **Quiz Quest** | 5 questions per topic (25 total), +50 XP per correct answer |
| **Build Study Plan** | Generate customized remediation plan based on quiz mistakes |
| **Dragon Boss Fight** | Battle the Misinformation Dragon with factual counter-arguments |
| **Combat System** | HP bar, damage calculation, victory/defeat states |

### Tab 4: 🧪 Sandbox / Trophy Room

| Component | Description |
|-----------|-------------|
| **Debate Arena** | Socratic dialogue between Dr. Analogy 🎩 and The Strict Compiler 🤖 |
| **Concept Alchemist** | Brew analogies: pair technical concepts with everyday metaphors (10 styles) |
| **Critique Sandbox** | Essay submission with factual audit + 3 progressive hints |
| **Trophy Room** | Unlock achievement badges (First Quest, Dragon Slayer, Debate Sage, etc.) |

### Tab 5: ⚙️ System Telemetry

| Component | Description |
|-----------|-------------|
| **Telemetry Log** | Real-time reasoning steps from the orchestrator agent |
| **MCP Server Logs** | Raw MCP server input/output streams |

---

## 🛠️ Technical Stack

### Development Tools

**GitHub Copilot** was used throughout the development process:
- **Code Generation** — Boilerplate Gradio layouts, Azure AI Search client setup, agent scaffolding
- **Refactoring** — Button centering, layout improvements, function extraction
- **Debugging** — Error analysis, fix suggestions, test script generation
- **Documentation** — README drafting, inline comments, verification scripts
- **Iteration Speed** — Rapid prototyping across 16 development rounds with automated verification

Copilot accelerated development by handling repetitive patterns while maintaining focus on architecture and user experience decisions.

### Architecture Components

| Component | Implementation |
|-----------|----------------|
| **Cloud Grounding (Foundry IQ)** | `@tool` decorated function using `azure.search.documents.SearchClient` |
| **LLM Client** | `OpenAIChatClient` pointing to Mistral endpoint (`https://api.mistral.ai/v1`) |
| **MCP Lifecycle** | `MCPStdioTool` with async context manager for `src/mcp_server.py` |
| **Memory Persistence** | `MemoryFileStore` + `MemoryContextProvider` bound to `learner_id` |
| **Rate Limit Fallback** | Global `_USE_MISTRAL_FALLBACK` flag switches all calls to Mistral SDK on first 429 |

---

## 🚀 Quick Start

### Prerequisites

- Python 3.10 or higher
- Mistral API key (https://console.mistral.ai)
- Azure AI Search resource (for Foundry IQ grounding)
- Azure CLI (optional, for authentication)

### Installation

```
# Install dependencies
pip install -r requirements.txt
```

### Configuration

1. **Create `.env` file:**

```powershell
Copy-Item .env.example .env
```

2. **Add credentials:**

```env
# Mistral AI Configuration
MISTRAL_API_KEY="your-mistral-api-key"
MISTRAL_MODEL="mistral-large-latest"

# Azure AI Search (Foundry IQ) - Cloud Grounding
FOUNDRY_IQ_SEARCH_ENDPOINT="https://your-search-service.search.windows.net"
FOUNDRY_IQ_KNOWLEDGE_BASE="cozy-study-knowledge-base"
FOUNDRY_IQ_API_KEY="your-azure-search-key"
FOUNDRY_IQ_API_VERSION="2024-07-01"

# Optional: Azure CLI Authentication
# AZURE_TENANT_ID="your-tenant-id"
# AZURE_SUBSCRIPTION_ID="your-subscription-id"
```

3. **Provision Azure Resources (if needed):**

```powershell
# Login to Azure
az login

# Run Foundry IQ setup script
.\scripts\setup-foundry-iq-rest.ps1

# Or deploy knowledge base with documents
python deploy_foundry_iq_kb.py
```

### Run the App

```powershell
python app.py
```

Open browser to `http://127.0.0.1:7860`

---

## 📁 Project Structure

```
Agents League Hackathon/
├── app.py                      # Main Gradio application (5 tabs)
├── requirements.txt            # Python dependencies
├── .env.example               # Environment template
├── .gitignore                 # Git ignore rules
├── README.md                  # This file
├── deploy_foundry_iq_kb.py    # Azure AI Search KB deployment script
│
├── data/
│   ├── topic_python_cs.txt           # Topic: Python Programming
│   ├── topic_cloud_architecture.txt  # Topic: Cloud Architecture
│   ├── topic_international_compliance.txt  # Topic: International Compliance
│   ├── topic_cognitive_science.txt   # Topic: Cognitive Science
│   ├── topic_antitrust_metrics.txt   # Topic: Antitrust Metrics
│   └── memory/                # Session memory storage (learner profiles)
│
├── scripts/
│   ├── setup-foundry-iq.ps1          # Azure CLI provisioning
│   └── setup-foundry-iq-rest.ps1     # REST API provisioning
│
└── src/
    ├── agents/
    │   ├── peers.py           # Peer network agent (Sora, Ben, Luna)
    │   ├── alchemist.py       # Concept Alchemist agent
    │   ├── dragon.py          # Dragon boss battle agent
    │   └── scheduler.py       # Study scheduler agent
    ├── foundry_iq_client.py   # Azure AI Search REST API client
    ├── grounding.py           # FoundryIQGrounder (cloud-first + local fallback)
    ├── framework.py           # Agent framework setup
    ├── tools.py               # Tool definitions with topic filtering
    ├── mcp_server.py          # MCP stdio server for local tools
    ├── memory.py              # Memory persistence (MemoryFileStore)
    ├── math_engines.py        # Ebbinghaus, entropy, combat calculations
    └── telemetry.py           # Telemetry logging
```

---

## 🎮 How to Play

### 1. Enter the Cabin
- Enter your **Learner ID** (any name, e.g., "student_alex")
- Click **"Enter Cabin"** to initialize dashboard
- Your progress persists across sessions!

### 2. Study & Learn
- **Select a topic** from the Universal Topic Selector (applies to all tabs)
- **Fetch Grounded Notes** to get AI-generated study materials from Azure
- **Review flashcards** with spaced repetition
- **Build Study Plan** for personalized remediation

### 3. Test Your Knowledge
- **Take quizzes** (5 questions per topic, +50 XP each)
- **Battle the Dragon** by submitting factual counter-arguments
- **Earn trophies** for achievements (First Quest, Dragon Slayer, etc.)

### 4. Deepen Understanding
- **Watch debates** between Dr. Analogy and The Strict Compiler
- **Brew analogies** by pairing concepts with metaphors (10 styles)
- **Write essays** and get AI critique with progressive hints

### 5. Monitor Progress
- **Streak Ring** — Track daily study streaks
- **Weekly XP** — See your study progress
- **Shannon Entropy** — Measure study diversity (Generalist/Balanced/Specialist)

---

## 🏆 Achievement Badges

| Badge | How to Unlock |
|-------|---------------|
| 🎯 First Quest | Complete your first quiz |
| 🐉 Dragon Slayer | Defeat the Misinformation Dragon |
| 📝 Perfectionist | Score 9+/10 on essay critique |
| 🎩 Debate Sage | Participate in a Socratic debate |
| 🧠 Memory Monk | Master all flashcards in a topic |
| ⚡ Speed Reader | Fetch grounded notes 10 times |
| 🍵 Alchemist Apprentice | Brew 5 analogies |
| 📈 Diversity Champion | Achieve Generalist entropy (>75%) |


---

## 📝 License

This project is licensed under the **MIT License** — see the [LICENSE](LICENSE) file for details.

This project was created for the **Agents League Hackathon** as an educational demonstration of Microsoft Agent Framework capabilities.

---

## 🙏 Acknowledgments

- **Microsoft Agent Framework** — Agent orchestration and MCP lifecycle
- **Mistral AI** — LLM completions with rate limit resilience
- **Azure AI Search** — Cloud-based Foundry IQ grounding
- **Gradio** — Beautiful, responsive UI components
- **Agents League** — Hackathon organization and support

---



**Happy studying! 🌿📚🎮**

*"The cozy cabin where learning meets play."*
