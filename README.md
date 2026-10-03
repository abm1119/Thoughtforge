# ⚒️ THOUGHTS AI (THOUGHTFORGE)
> **The Intelligent Content Lifecycle Engine: From Raw Cognition to Digital Legacy.**

[![FastAPI](https://img.shields.io/badge/API-FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Streamlit](https://img.shields.io/badge/UI-Streamlit-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)](https://streamlit.io/)
[![Cohere](https://img.shields.io/badge/Intelligence-Cohere_V2-7B1FA2?style=for-the-badge&logo=cohere&logoColor=white)](https://cohere.com/)
[![SQLModel](https://img.shields.io/badge/Data-SQLModel-003B57?style=for-the-badge&logo=python&logoColor=white)](https://sqlmodel.tiangolo.com/)

ThoughtsAI is a professional-grade **AI content orchestrator** designed for the high-impact creator. It bridges the "Messy Middle"—the friction between having a raw thought and publishing a polished, brand-aligned post. By combining a **Universal Capture** system with a **Persona Synthesis Engine**, it acts as a digital ghostwriter that sounds exactly like you.

---

## 🏛️ 1. Technical Architecture & Data Flow

ThoughtsAI follows a **Decoupled Client-Server Architecture** optimized for sub-second responses and high-fidelity generation.

```mermaid
graph TD
    subgraph "The Presentation Layer (Frontend)"
        UI[Streamlit Interactive App]
    end

    subgraph "The Orchestration Layer (Backend)"
        API[FastAPI Server]
        Auth[Identity Management]
        Orch[AI Strategy Service]
    end

    subgraph "The Intelligence Layer (LLMs)"
        Groq[Groq: Inference Speed Engine]
        Cohere[Cohere V2: Cognitive Architect]
    end

    subgraph "The Persistence Layer"
        DB[(SQLite / SQLModel)]
        Notion[[Notion API Archive]]
    end

    UI <-->|RESTful JSON| API
    API -->|ORM| DB
    API --> Orch
    Orch -->|Streaming/Batch| Groq
    Orch -->|V2 Message API| Cohere
    API -->|Webhook Sync| Notion
```

---

## 🚀 2. Core Pillars of the Forge

### 🎭 **Voice Profile Synthesis**
The engine builds a **Persistent Writing Persona** by analyzing user-provided tone samples.
*   **Cadence Analysis:** Mimics your specific sentence rhythm (short/punchy vs. long/flowing).
*   **Lexicon Mapping:** Captures your unique technical vocabulary and emoji usage style.
*   **Audience Steering:** Automatically adjusts the complexity of output based on your target demographic.

### 🧠 **Universal Daily Capture**
A high-throughput, low-friction "Brain Dump" interface.
*   **Semantic Anchoring:** Users use input tags (e.g., *Building in Public*, *Learning*) to anchor the AI's focus on specific themes.
*   **Source of Truth:** The system is strictly constrained to only use the provided capture text, preventing AI "hallucinations."

### 🔌 **Multi-Model Orchestration**
Choose your engine based on the content's complexity:
*   **Groq Engine:** Near-instant generation using `llama-3.1-70b-versatile`.
*   **Cohere Engine:** Utilizes the flagship `command-a-03-2025` via the **ClientV2 API**, designed for high-precision RAG and complex storytelling with a 256k context window.

---

## 🛠️ 3. Advanced Implementation Details

### **The Ghostwriter Pipeline (`backend/services/ai_service.py`)**
We employ a **Tiered Prompting Strategy**. Every generation request is a composition of:
1.  **System Strategy:** Defines the professional "Ghostwriter" persona and platform-specific constraints.
2.  **Persona Context:** Injects the user's analyzed Voice Profile.
3.  **Source Data:** The raw, unfiltered daily input.
4.  **Strategic Frameworks:** Applies proven hooks and engagement structures (e.g., *Hook -> Transition -> Value -> CTA*).

### **Data Integrity (`shared/models.py`)**
Using **SQLModel**, we ensure total type safety between our Python logic and our SQLite storage. The schema supports historical tracking of every session, reflection, and generated post.

---

## 💻 4. Developer Setup & Operations

### **Environment Configuration**
1.  **Clone & Install:**
    ```bash
    git clone https://github.com/your-org/thoughts-ai.git
    cd thoughts-ai
    pip install -r requirements.txt
    ```

2.  **Secret Management:**
    Copy the `.env.example` file to `.env` and replace the placeholder values with your actual API keys:
    ```bash
    cp .env.example .env
    ```
    
    Then edit the `.env` file to add your actual API keys. **Never commit real API keys to the repository.**
    
    Example `.env` contents:
    ```env
    # AI Providers
    GROQ_API_KEY=your_actual_groq_api_key_here
    COHERE_API_KEY=your_actual_cohere_api_key_here
    NOTION_API_TOKEN=your_actual_notion_api_token_here

    # Django Secret Key (change this in production)
    SECRET_KEY=your_secret_key_here

    # Database
    DATABASE_URL=sqlite:///./thoughtforge.db

    # Debug settings
    DEBUG=True

    # Other settings
    ALLOWED_HOSTS=localhost,127.0.0.1
    ```

### **Execution Control**
Launch the ecosystem in two dedicated terminal sessions:

| Service | Command | Port | Responsibility |
| :--- | :--- | :--- | :--- |
| **Backend** | `uvicorn backend.main:app --reload` | 8000 | API Orchestration & DB |
| **Frontend** | `streamlit run frontend/ui.py` | 8501 | User Experience & Visuals |

The Streamlit server sends WebSocket keepalive pings every 15 seconds to reduce
idle connection resets on Windows and networks with short idle timeouts. Run the
frontend command from the project root so `.streamlit/config.toml` is loaded.

---

## 📓 5. Notion Integration Guide
ThoughtsAI includes a robust **Archive Service** for Notion:
*   **Smart-Chunking:** Automatically splits long articles into 2000-character blocks to comply with Notion API limits.
*   **Schema Automation:** If your Notion database lacks properties like `Status` or `Content Type`, the app automatically patches the schema to add them.
*   **Persistence:** Link your generated posts directly to your Notion workspace for a permanent digital garden.

---

## 🗺️ 6. Future Roadmap
- [ ] **Multi-User Auth:** JWT-based secure login.
- [ ] **Voice Capture:** Real-time audio transcription integration.
- [ ] **Visual Engine:** AI-generated images matched to every post.
- [ ] **Direct Scheduling:** Integration with Buffer/Taplio/LinkedIn APIs.

---
*Developed with architectural rigor. Designed for the creators of the future.* ⚒️
