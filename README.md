# Axiom

**Multi-Agent AI Framework for FinCEN-Compliant SAR Narrative Generation**

Axiom is an agentic system that automates Suspicious Activity Report (SAR) drafting using a **Perceive-Reason-Act** architecture, **Agent-as-a-Judge** validation, and **AI-Privacy Guard** protection.

---

### 🚀 Core Features
- **10-Stage Pipeline**: From PII masking to iterative compliance refinement.
- **Dynamic Orchestration**: Intelligent agent spawning based on detected crime typologies.
- **External Intel (MCP)**: Live sanctions (OFAC/UN/EU), PEP, and adverse media screening.
- **Compliance Judge**: Automated scoring across 8 regulatory dimensions.
- **Privacy First**: Integrated PII anonymization layer for secure LLM processing.

### 🏗️ Architecture
- **Agents**: Planning, Crime Detection, External Intel, 7× Typology Experts, Narrative Gen, Compliance Judge.
- **Models**: Optimized for Llama 3.3 (70B) for drafting and Mistral/Llama 3.2 for planning.
- **Backend**: FastAPI & Gradio.
- **Frontend**: React (Vite).

---

### 🛠️ Setup & Running

#### 1. Prerequisites
- Python 3.12+
- Node.js & npm (for React frontend)
- HuggingFace API Token

#### 2. Installation
```bash
# Install Python dependencies
pip install -r requirements.txt

# Install Frontend dependencies
cd frontend && npm install && cd ..

# Install Root dependencies (required for unified startup)
npm install
```

#### 3. Configuration
Create a `.env` file in the root:
```env
HF_TOKEN=hf_your_token_here
GEMINI_API_KEY=AIza... (optional for Gemini models)
```

#### 4. Execution
You can run the application in three ways. **Ensure you are in the project root directory (`Barclays_hackathon`) when running these commands.**

**A. Unified (React Frontend + FastAPI Backend)**
Runs both the frontend (`localhost:5173`) and backend (`localhost:8000`) simultaneously.
```bash
npm start
```

**B. Web Interface (Gradio)**
```bash
python app.py
```

**C. Command Line (CLI)**
```bash
# List cases
python main.py list

# Run a case
python main.py run elder_exploitation
```

**D. API Server (FastAPI)**
```bash
python -m uvicorn backend.main:app --reload
```

---
*Research implementation. See documentation for full architecture details.*
