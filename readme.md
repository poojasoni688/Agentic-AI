Agentic DeepWiki Dashboard:

🛠️ Tech Stack
Frontend: Streamlit
LLM Layer: LangChain (ChatOpenAI)
Model Serving: vLLM / Gaudi / OpenAI-compatible APIs
PDF Generation: reportlab
Web Scraping: BeautifulSoup + Requests
Git Integration: GitPython

An LLM-powered, DeepWiki-style documentation system that automatically analyzes GitHub repositories and generates architecture docs, persona-based insights, system views, and vendor comparisons.

Built with Streamlit + LangChain + LLM inference endpoints, this tool helps engineers, sysadmins, and researchers understand complex AI systems like production-grade documentation (similar to NVIDIA-style docs).

Features:
Repository Intelligence:
Auto-clones GitHub repositories
Scans codebase for:
Infrastructure
Inference
Training
GPU usage
Compiler optimizations
Generates structured technical documentation


LLM-Powered Documentation:
Generates:
📄 Overview (NVIDIA-style)
🏗️ Architecture breakdown
🧩 Component-level insights
Uses custom LLM endpoint (Gaudi / vLLM / OpenAI-compatible)

Persona-Based Views DeepWiki generates insights for:

Sysadmin & GPU Infra Developer
Application Developer
Orchestrator / Inference Deployer
AI Researcher / Data Scientist
GPU Performance Engineer
Frontier Model Researcher

Each persona includes:
Role summary
Architecture view
Workflows
Bottlenecks & risks
Optimization focus

System View (End-to-End):
Persona dependency graph
Training lifecycle
Inference lifecycle
Feedback & optimization loops

Vendor Comparison Engine:
1. NVIDIA vs Intel Gaudi (Driver-Level)
Auto-crawls documentation
Extracts and summarizes pages
Performs sysadmin-level comparison
Outputs:
Feature scoring
Gap analysis
Risk assessment
Recommendations

2.Repo vs TensorRT-LLM Benchmark
Compares your repo with production-grade systems
Metrics:
Model readiness
Infra maturity
Observability
CI/CD
Scalability
Generates:
KPI score table
Missing capabilities
Production readiness summary

📂 Relevant File Detection
Shows context-aware files per page:
Architecture
Overview
Personas
System view

💬 Contextual Chat
Ask questions about:
Architecture
System design
Repo functionality
LLM answers grounded in generated documentation

📥 PDF Export
Export full DeepWiki as a professional PDF
Includes:
Overview
Architecture
Personas
System view

🧪 Example Workflow
Paste a GitHub repo URL
Click "Index Repository"
Navigate:
Overview
Architecture
Personas
System View
Run:
Vendor comparison
Sysadmin scoring
Export PDF
