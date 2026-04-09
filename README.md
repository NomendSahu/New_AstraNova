---
title: CyberCrime Investigator AI
emoji: 🛡️
colorFrom: indigo
colorTo: blue
sdk: docker
app_port: 7860
pinned: false
---

# 🛡️ CyberCrime Investigator AI
**Meta PyTorch OpenEnv Hackathon 2026 Official Submission**

> CyberCrime Investigator AI is a full-fledged Reinforcement Learning (RL) application designed as an autonomous digital forensic analyst. Powered by a Meta OpenEnv / Gymnasium standardized environment, it dynamically investigates digital fraud, limits token costs, and autonomously discovers ground truth.

---

## 🚀 Deployment on Hugging Face Spaces

### One-Click Deploy
1. Click the "Deploy" button at the top of this Space
2. Go to **Settings → Secrets**
3. Add these secrets:
   - `HF_TOKEN`: Your Hugging Face API token ([Get one here](https://huggingface.co/settings/tokens))
   - `API_BASE_URL`: API endpoint (default: `https://api.openai.com/v1`)
   - `MODEL_NAME`: Model name (default: `gpt-4o-mini`)

That's it! The app will automatically load secrets and start running.

---

## 🏆 Why this project stands out

We built more than just a chatbot wrapper—we engineered a fully compliant computational RL environment designed around rigorous agentic reasoning.

### 1. Native Gymnasium Compliance
The core intelligence sits atop a `gymnasium.Env` subclass (`env.py`) using:

### 2. Dynamic Live Instantiation
- Users input real scam complaints  
- LLM extracts entities (IP, UPI, etc.)  
- Generates a fresh RL environment dynamically  

### 3. Dual-Inference Failsafe
- Primary: OpenAI  
- Fallback: Hugging Face (`gemma-2-2b-it`)  
- Ensures zero downtime  

---

## 🧠 System Architecture

```mermaid
graph TD
    A[Complaint] --> B[LLM Parser]
    B --> C[Gym Env Reset]
    C --> D[Observation]
    D --> E[Agent Decision]
    E --> F[Tool Use]
    F --> G[Env Step]
    G --> D
    E --> H[Final Verdict]