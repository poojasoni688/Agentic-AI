# deepwiki_agentic_dashboard_final.py
# Full DeepWiki-style Agentic Dashboard with Personas, System View,
# Context Chat, Relevant Source Files, TOC, and PDF Export

import os
import streamlit as st
from git import Repo
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage
import re
import json
import requests
import pandas as pd
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse



# ---------------- PDF EXPORT ----------------
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet

# ============================================================
# PAGE CONFIG
# ============================================================

st.set_page_config(
    page_title="Agentic DeepWiki",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ============================================================
# LLM SETUP
# ============================================================

llm = ChatOpenAI(
    model="meta-llama/Llama-4-Scout-17B-16E-Instruct",
    base_url=os.getenv("GAUDI_LLM_ENDPOINT", "http://localhost:8001/v1"),
    api_key="EMPTY",
    temperature=0
)

# ============================================================
# PERSONAS
# ============================================================

PERSONAS = {
    "Sysadmin & GPU Infrastructure Developer": {
        "responsibilities": [
            "Provisioning nodes and GPUs",
            "Cluster health and monitoring",
            "Networking, storage, and drivers",
            "Runtime and firmware stability"
        ]
    },
    "Application Developer": {
        "responsibilities": [
            "API integration",
            "Latency handling",
            "SDK usage",
            "Request formatting"
        ]
    },
    "Orchestrator / Inference Deployer": {
        "responsibilities": [
            "Deploy inference endpoints",
            "Configure SLOs",
            "Autoscaling and rollout"
        ]
    },
    "AI Model Research / Data Scientist": {
        "responsibilities": [
            "Fine-tuning pipelines",
            "Metrics and evaluation",
            "Dataset handling"
        ]
    },
    "GPU Performance Developer": {
        "responsibilities": [
            "Kernel profiling",
            "Memory optimization",
            "Custom kernel development"
        ]
    },
    "AI Frontier Model Researcher": {
        "responsibilities": [
            "Architecture design",
            "Scaling research",
            "Novel layers"
        ]
    }
}

# ============================================================
# STATIC ANALYSIS KEYWORDS
# ============================================================

KEYWORDS = {
    "infra": ["docker", "k8s", "helm", "deployment", "terraform"],
    "inference": ["serve", "inference", "predict", "endpoint"],
    "training": ["train", "finetune", "optimizer", "loss"],
    "model": ["model", "checkpoint", "weights"],
    "gpu": ["cuda", "gaudi", "hpu", "habana"],
    "compiler": ["triton", "xla", "cutlass"]
}

# ============================================================
# REPO UTILITIES
# ============================================================

def clone_repo(repo_url, base_dir="repos"):
    os.makedirs(base_dir, exist_ok=True)
    name = repo_url.split("/")[-1].replace(".git", "")
    path = os.path.join(base_dir, name)

    if not os.path.exists(path):
        Repo.clone_from(repo_url, path)

    return path


def scan_files(repo_path):
    files = []
    for root, _, filenames in os.walk(repo_path):
        for f in filenames:
            if f.endswith((".py", ".yaml", ".yml", ".json", ".sh", ".md")):
                files.append(os.path.join(root, f))
    return files


def analyze_files(files):
    summary = {k: [] for k in KEYWORDS}
    for f in files:
        name = os.path.basename(f).lower()
        for category, words in KEYWORDS.items():
            for w in words:
                if w in name:
                    summary[category].append(f)
    return summary


def infer_facts(summary):
    facts = []
    if summary["infra"]: facts.append("Infrastructure and deployment layer present.")
    if summary["inference"]: facts.append("Inference serving components implemented.")
    if summary["training"]: facts.append("Training and fine-tuning pipelines included.")
    if summary["model"]: facts.append("Model artifacts managed.")
    if summary["gpu"]: facts.append("Accelerator runtimes present.")
    if summary["compiler"]: facts.append("Kernel or compiler optimization present.")
    if not facts: facts.append("General application repository.")
    return facts

# ============================================================
# RELEVANT FILE DETECTION (DeepWiki Style)
# ============================================================

def get_relevant_files_for_page(page, summary):
    relevant = []

    if page == "Overview":
        relevant = summary["model"] + summary["inference"] + summary["infra"]

    elif page == "Architecture":
        relevant = summary["compiler"] + summary["gpu"] + summary["inference"] + summary["infra"]

    elif page == "Personas":
        relevant = summary["training"] + summary["model"] + summary["gpu"]

    elif page == "System View":
        relevant = summary["infra"] + summary["inference"] + summary["gpu"]

    relevant = list(dict.fromkeys(relevant))[:15]
    return relevant

# ============================================================
# LLM AGENTS
# ============================================================

def intro_vllm_agent():
    prompt = """
You are DeepWiki Architecture Documentation Generator.

Generate a **professional, NVIDIA-style technical overview** of this repository
similar to TensorRT-LLM documentation.

Follow EXACT structure and tone used in official system docs.

Sections to generate:

## Purpose and Scope
- What problem this system solves
- Who this library / system is for
- Where it fits in production AI stacks

## What This System Does
- Core capabilities
- Main runtime responsibilities
- Execution model overview

## Core System Architecture
- Major subsystems and their responsibilities
- Execution flow between components
- Backend and frontend separation
- Use actual module and class names when possible

## External Ecosystem Integration
- Frameworks integrated (PyTorch, Triton, CUDA, NCCL, vLLM, etc.)
- Model loading paths
- Serving / deployment integration

## Key Features and Capabilities
Present as table-style sections:
- Batching
- Scheduling
- Memory management
- Parallelism
- Quantization
- Kernel optimization
- Caching
- Speculative decoding (if present)

## Supported Models and Execution Modes
- Model families supported
- Execution backends
- Multi-GPU / multi-node support

## Supported Hardware and Software
- GPU / accelerator types
- Runtime requirements
- OS / driver expectations

## Command-Line Tools and APIs
- CLI tools if present
- Python APIs
- Entry points

## Project Structure
Explain major folders:
- core runtime
- models
- serving
- optimization
- tests
- infra

## Getting Started
- Installation
- Minimal example
- Common workflows

## Versioning, License, and Maturity
- Stability
- Production readiness
- License type

Style:
- Technical, formal, architecture-grade
- Similar to NVIDIA official docs
- No marketing tone
- Precise, structured, engineering-focused
"""
    return llm.invoke([HumanMessage(content=prompt)]).content


def llm_architecture_reasoner(facts):
    prompt = f"""
Generate DeepWiki Architecture Documentation.

Facts:
{chr(10).join(facts)}

Sections:
## Architecture Overview
## Core Components
## Request / Inference Lifecycle
## KV Cache & Scheduling
## Infrastructure & Performance
"""
    return llm.invoke([HumanMessage(content=prompt)]).content


def llm_persona_deepwiki(persona, pdata, facts):
    prompt = f"""
Generate DeepWiki PERSONA PAGE.

Persona: {persona}

Responsibilities:
{chr(10).join(pdata.get('responsibilities', []))}

Repository Facts:
{chr(10).join(facts)}

Sections:
## Role Summary
## Architecture View (ASCII TREE)
## Explain in detail
## Core Components
## Workflows
## Bottlenecks & Risks
## Optimization Focus
"""
    return llm.invoke([HumanMessage(content=prompt)]).content


def llm_global_system_view():
    prompt = """
Generate DeepWiki SYSTEM VIEW.

Sections:
## Persona Dependency Graph (ASCII)
## Collaboration Flow
## End-to-End Training Lifecycle
## End-to-End Inference Lifecycle
## Feedback & Optimization Loops
"""
    return llm.invoke([HumanMessage(content=prompt)]).content


def contextual_chat(page_name, page_content, user_question):
    prompt = f"""
You are a DeepWiki agent.

Current Page: {page_name}

Documentation:
{page_content}

User Question:
{user_question}

Answer clearly, referencing architecture and components.
"""
    return llm.invoke([HumanMessage(content=prompt)]).content

# ============================================================
# PDF EXPORT
# ============================================================

def build_full_wiki_document(state):
    sections = []

    if "intro" in state:
        sections.append(("vLLM Overview", state["intro"]))

    if "architecture" in state:
        sections.append(("Architecture", state["architecture"]))

    for k in state:
        if k.startswith("persona_"):
            persona_name = k.replace("persona_", "")
            sections.append((f"Persona: {persona_name}", state[k]))

    if "system_view" in state:
        sections.append(("System View", state["system_view"]))

    return sections


def export_pdf(sections, filename="deepwiki_document.pdf"):
    doc = SimpleDocTemplate(filename)
    styles = getSampleStyleSheet()
    story = []

    story.append(Paragraph("Agentic DeepWiki Documentation", styles["Title"]))
    story.append(Spacer(1, 30))

    for title, content in sections:
        story.append(Paragraph(title, styles["Heading1"]))
        story.append(Spacer(1, 10))

        for line in content.split("\n"):
            if line.strip():
                story.append(Paragraph(line, styles["BodyText"]))
                story.append(Spacer(1, 4))

        story.append(Spacer(1, 20))

    doc.build(story)
    return filename

# ============================================================
# VENDOR COMPARISON UTILITIES
# ============================================================

SYSADMIN_FEATURES = [
    "Driver installation simplicity",
    "Package manager integration",
    "Kernel / DKMS handling",
    "Card discovery & validation",
    "Upgrade & rollback support",
    "Diagnostics & CLI tooling",
    "Multi-GPU readiness",
    "Automation & scripting friendliness"
]
# ============================================================
# DOC LINK EXTRACTION (PER-PAGE AGENTIC CRAWL)
# ============================================================

def extract_links_from_page(url, base_domain=None, limit=10):
    headers = {"User-Agent": "Mozilla/5.0"}
    resp = requests.get(url, headers=headers, timeout=20)
    soup = BeautifulSoup(resp.text, "html.parser")

    links = []
    for a in soup.find_all("a", href=True):
        href = a["href"]

        # Normalize relative URLs
        if href.startswith("/"):
            if base_domain:
                href = base_domain + href

        if href.startswith("http") and ("docs" in href or "installation" in href.lower()):
            links.append(href)

    # Deduplicate and limit
    links = list(dict.fromkeys(links))[:limit]
    return links


def fetch_and_summarize_links(llm, links, vendor_name):
    summaries = []

    for link in links:
        try:
            text = fetch_web_doc(link, max_chars=4000)

            prompt = f"""
You are a Senior Datacenter Sysadmin.

Explain this {vendor_name} driver documentation page in DeepWiki style:

URL: {link}

Content:
{text}

Provide:
- What this page configures
- Why it matters operationally
- What Sysadmins should care about
- Any risks or caveats
"""

            summary = llm.invoke([HumanMessage(content=prompt)]).content

            summaries.append({
                "url": link,
                "summary": summary
            })

        except Exception as e:
            summaries.append({
                "url": link,
                "summary": f"Failed to process link: {e}"
            })

    return summaries


def fetch_web_doc(url, max_chars=6000):
    headers = {"User-Agent": "Mozilla/5.0"}
    resp = requests.get(url, headers=headers, timeout=20)
    soup = BeautifulSoup(resp.text, "html.parser")

    texts = []
    for tag in soup.find_all(["h2", "h3", "p", "li"]):
        t = tag.get_text(strip=True)
        if len(t) > 40:
            texts.append(t)

    raw = "\n".join(texts)

    # Hard truncate to avoid context overflow
    if len(raw) > max_chars:
        raw = raw[:max_chars]

    return raw



# ============================================================
# AUTO DOC CRAWLER FROM MAIN LINK (HABANA)
# ============================================================

def crawl_all_internal_links(main_url, limit=40):
    headers = {"User-Agent": "Mozilla/5.0"}
    resp = requests.get(main_url, headers=headers, timeout=20)
    soup = BeautifulSoup(resp.text, "html.parser")

    base_domain = "{uri.scheme}://{uri.netloc}".format(uri=urlparse(main_url))

    links = set()

    for a in soup.find_all("a", href=True):
        href = a["href"]
        full_url = urljoin(base_domain, href)

        if full_url.startswith(base_domain) and "/en/latest/" in full_url:
            links.add(full_url.split("#")[0])

    return list(links)[:limit]


def extract_clean_page_text(url, max_chars=6000):
    headers = {"User-Agent": "Mozilla/5.0"}
    resp = requests.get(url, headers=headers, timeout=20)
    soup = BeautifulSoup(resp.text, "html.parser")

    for tag in soup(["nav", "footer", "aside", "script", "style"]):
        tag.decompose()

    text = soup.get_text(separator="\n")
    clean_lines = [l.strip() for l in text.splitlines() if len(l.strip()) > 40]

    return "\n".join(clean_lines)[:max_chars]


def llm_explain_doc_page(llm, page_url, content):
    prompt = f"""
You are generating DeepWiki documentation for Intel Gaudi platform.

Page URL:
{page_url}

Content:
{content}

Explain:
- What this page covers
- Which subsystem it belongs to (install, training, inference, drivers, orchestration, profiling, etc.)
- Who this page is for (sysadmin, ML engineer, platform engineer)
- Key tools or APIs mentioned
- Why this page matters operationally

Format as DeepWiki-style documentation.
"""
    return llm.invoke([HumanMessage(content=prompt)]).content


def build_deepwiki_from_main_link(llm, main_url, max_pages=25):
    all_links = crawl_all_internal_links(main_url, limit=max_pages)

    deepwiki_pages = []

    for url in all_links:
        try:
            raw_text = extract_clean_page_text(url)
            summary = llm_explain_doc_page(llm, url, raw_text)

            deepwiki_pages.append({
                "url": url,
                "summary": summary
            })
        except Exception as e:
            deepwiki_pages.append({
                "url": url,
                "summary": f"❌ Failed to process: {str(e)}"
            })

    return deepwiki_pages


def llm_sysadmin_vendor_comparison(llm, habana_text, nvidia_text):
    prompt = f"""
You are a Senior Datacenter Sysadmin and Platform Architect.

Compare NVIDIA vs Habana ONLY from a Sysadmin operational perspective.

Features:
{SYSADMIN_FEATURES}

For each feature:
- Explain NVIDIA handling
- Explain Habana handling
- Declare WINNER
- Explain what the LOSER is missing
- Assign score (1–5) for each vendor

At the end, OUTPUT STRICT JSON in this format:

{{
  "rows": [
    {{
      "feature": "...",
      "nvidia_score": 5,
      "habana_score": 3,
      "winner": "NVIDIA",
      "loser_missing": "...",
      "reason": "..."
    }}
  ],
  "total": {{"nvidia": 0, "habana": 0}},
  "final_winner": "NVIDIA",
  "summary": "..."
}}

Use only the docs below.

=== NVIDIA DOC ===
{nvidia_text}

=== HABANA DOC ===
{habana_text}
"""

    result = llm.invoke([HumanMessage(content=prompt)]).content

    match = re.search(r"\{.*\}", result, re.S)
    if not match:
        return None, result

    data = json.loads(match.group())
    return data, result

# ============================================================
# SYSADMIN REPO VS TENSORRT-LLM SCORING
# ============================================================

def fetch_github_repo_stats(repo_url):
    """
    Collect quantitative health & readiness metrics from GitHub
    """
    api_url = repo_url.replace("https://github.com/", "https://api.github.com/repos/")
    r = requests.get(api_url)
    data = r.json()

    issues_url = api_url + "/issues?state=open"
    issues = requests.get(issues_url).json()

    return {
        "stars": data.get("stargazers_count", 0),
        "forks": data.get("forks_count", 0),
        "open_issues": data.get("open_issues_count", 0),
        "watchers": data.get("watchers_count", 0),
        "language": data.get("language", "unknown"),
        "health_score": max(0, 5 - min(5, data.get("open_issues_count", 0) // 50)),
    }

# ============================================================
# DRIVER DOC GAP DETECTION (DOC-AWARE)
# ============================================================

def detect_driver_gaps(nvidia_text, habana_text):
    gaps = {}

    for category, capabilities in NVIDIA_DRIVER_BASELINE.items():
        missing = []
        for cap in capabilities:
            key = cap.lower().split()[0]
            if key not in habana_text.lower():
                missing.append(cap)

        if missing:
            gaps[category] = missing

    return gaps


def analyze_repo_readiness(files):
    """
    Determine Model / Platform readiness level from structure
    """
    names = " ".join(files).lower()

    if "serve" in names and "executor" in names and "models" in names:
        return "Performant", 5
    elif "models" in names and "inference" in names:
        return "Full Support", 4
    elif "model" in names:
        return "Functional", 3
    else:
        return "Not Supported", 1


def analyze_sysadmin_capabilities(files):
    names = " ".join(files).lower()

    score = 0
    if "docker" in names or "k8s" in names: score += 1
    if "helm" in names or "deployment" in names: score += 1
    if "monitor" in names or "prometheus" in names: score += 1
    if "driver" in names or "cuda" in names or "hpu" in names: score += 1
    if "ci" in names or "test" in names: score += 1

    return min(score, 5)

# ============================================================
# SYSADMIN GAP DETECTION (STATIC, REPO-AWARE)
# ============================================================

TRTLLM_SYSADMIN_BASELINE = {
    "Deployment": [
        "Dockerfiles",
        "Helm charts",
        "Kubernetes manifests"
    ],
    "Drivers & Runtime": [
        "CUDA compatibility matrix",
        "Driver validation",
        "SM capability checks"
    ],
    "Observability": [
        "Prometheus metrics",
        "Latency / throughput exporters",
        "Structured logging"
    ],
    "CI/CD": [
        "GitHub Actions",
        "Automated tests",
        "Release pipelines"
    ],
    "Scalability": [
        "Multi-GPU support",
        "Tensor parallelism",
        "Pipeline parallelism"
    ],
    "Operability": [
        "Health checks",
        "Warmup APIs",
        "Rolling upgrades"
    ]
}

# ============================================================
# NVIDIA DRIVER BASELINE (SYSADMIN VIEW)
# ============================================================

NVIDIA_DRIVER_BASELINE = {
    "Installation & Packaging": [
        "Multiple installation methods (runfile, apt, yum)",
        "Package manager integration",
        "DKMS support"
    ],
    "Compatibility & Validation": [
        "CUDA–driver compatibility matrix",
        "GPU model validation",
        "Kernel compatibility checks"
    ],
    "Diagnostics & Tooling": [
        "nvidia-smi",
        "Health and ECC reporting",
        "Persistence mode"
    ],
    "Upgrade & Rollback": [
        "Safe driver upgrades",
        "Rollback support",
        "Version pinning"
    ],
    "Multi-GPU & Datacenter": [
        "MIG support",
        "NVLink awareness",
        "Multi-GPU topology visibility"
    ]
}


def detect_sysadmin_gaps(files):
    """
    Deterministically detect what is missing compared to TensorRT-LLM
    """
    names = " ".join(files).lower()
    gaps = {}

    checks = {
        "Deployment": ["dockerfile", "helm", "k8s"],
        "Drivers & Runtime": ["cuda", "driver", "compatibility"],
        "Observability": ["prometheus", "metrics", "monitor"],
        "CI/CD": [".github", "workflow", "ci"],
        "Scalability": ["tensor_parallel", "pipeline_parallel", "multi_gpu"],
        "Operability": ["health", "readiness", "warmup"]
    }

    for category, keywords in checks.items():
        if not any(k in names for k in keywords):
            gaps[category] = TRTLLM_SYSADMIN_BASELINE[category]

    return gaps


def sysadmin_repo_vs_trtllm_scoring(user_repo_url, user_files):
    """
    Compare current repo vs TensorRT-LLM quantitatively for Sysadmin persona
    """

    # TensorRT-LLM fixed reference
    trtllm_url = "https://github.com/NVIDIA/TensorRT-LLM"

    user_stats = fetch_github_repo_stats(user_repo_url)
    trt_stats = fetch_github_repo_stats(trtllm_url)

    # Readiness
    user_readiness_label, user_readiness = analyze_repo_readiness(user_files)
    trt_readiness_label, trt_readiness = "Performant", 5   # Known production grade

    # Sysadmin capability score
    user_sys_score = analyze_sysadmin_capabilities(user_files)
    trt_sys_score = 5   # TensorRT-LLM enterprise grade

    # ---------------- GAP ANALYSIS ----------------
    missing_capabilities = detect_sysadmin_gaps(user_files)
    gap_analysis = llm_sysadmin_gap_analysis(llm, missing_capabilities)


    rows = []

    def add_row(name, u, t, u_label="", t_label=""):
        winner = "User Repo" if u > t else "TensorRT-LLM"
        rows.append({
            "metric": name,
            "user_score": u,
            "trtllm_score": t,
            "winner": winner,
            "user_state": u_label,
            "trt_state": t_label
        })

    # ---------------- METRICS ----------------

    add_row("Model Readiness", user_readiness, trt_readiness, user_readiness_label, trt_readiness_label)
    add_row("Health Score (Issues)", user_stats["health_score"], trt_stats["health_score"])
    add_row("Project Activity (Stars)", min(5, user_stats["stars"] // 500), min(5, trt_stats["stars"] // 500))
    add_row("Deployment & Infra Readiness", user_sys_score, trt_sys_score)
    add_row("Community Adoption", min(5, user_stats["forks"] // 200), min(5, trt_stats["forks"] // 200))

    total_user = sum(r["user_score"] for r in rows)
    total_trt = sum(r["trtllm_score"] for r in rows)

    final_winner = "User Repository" if total_user > total_trt else "TensorRT-LLM"

    summary = f"""
Sysadmin Evaluation Summary:

- User Repo total score: {total_user}
- TensorRT-LLM total score: {total_trt}

TensorRT-LLM is enterprise-grade with mature serving, CI, deployment, and hardware readiness.
User repository shows {'strong potential' if total_user > 15 else 'limited production readiness'}.

Recommendation:
{'User repo is competitive for datacenter usage.' if total_user > total_trt else 'TensorRT-LLM is better suited for production datacenter and GPU infrastructure environments.'}
"""

    return {
        "rows": rows,
        "total": {"user": total_user, "trtllm": total_trt},
        "final_winner": final_winner,
        "summary": summary,
        "gap_analysis": gap_analysis
    }

# ============================================================
# NVIDIA vs HABANA DRIVER GAP ANALYSIS AGENT
# ============================================================
# ============================================================
# DRIVER DOC PER-LINK EXPLAINER AGENT
# ============================================================

def llm_driver_doc_page_explainer(llm, vendor, page_url, page_text):
    prompt = f"""
You are a DeepWiki Driver Documentation Explainer.

Vendor: {vendor}
Page URL: {page_url}

Content:
{page_text}

Generate:
## What This Page Covers
## Key Configuration Steps
## Why This Matters for Sysadmins
## Operational Risks
## Best Practices
"""
    return llm.invoke([HumanMessage(content=prompt)]).content


def llm_driver_gap_analysis(llm, gap_map):
    prompt = f"""
You are a Senior Datacenter Sysadmin.

Analyze what Habana drivers lack compared to NVIDIA drivers.

Missing capability map (doc-derived):
{json.dumps(gap_map, indent=2)}

For EACH category:
- Explain what NVIDIA provides
- Why it matters operationally
- Risk for Habana-based clusters
- Concrete recommendation
- Priority: HIGH / MEDIUM / LOW

OUTPUT STRICT JSON ONLY:

{{
  "gaps": [
    {{
      "category": "...",
      "what_nvidia_has": "...",
      "why_it_matters": "...",
      "risk": "...",
      "recommendation": "...",
      "priority": "HIGH"
    }}
  ],
  "executive_summary": "..."
}}
"""
    raw = llm.invoke([HumanMessage(content=prompt)]).content
    match = re.search(r"\{.*\}", raw, re.S)
    return json.loads(match.group())

# ============================================================
# SYSADMIN GAP ANALYSIS AGENT (LLM)
# ============================================================

def llm_sysadmin_gap_analysis(llm, gap_map):
    prompt = f"""
You are a Senior NVIDIA Datacenter Platform Architect.

Compare a user repository against TensorRT-LLM.

Missing capability map:
{json.dumps(gap_map, indent=2)}

For EACH missing category:
- Explain what TensorRT-LLM provides
- Why it matters in production
- Operational risk
- Concrete recommendation
- Priority: HIGH / MEDIUM / LOW

OUTPUT STRICT JSON ONLY:

{{
  "gaps": [
    {{
      "category": "...",
      "what_nvidia_has": "...",
      "why_it_matters": "...",
      "risk": "...",
      "recommendation": "...",
      "priority": "HIGH"
    }}
  ],
  "executive_summary": "..."
}}
"""
    raw = llm.invoke([HumanMessage(content=prompt)]).content
    match = re.search(r"\{.*\}", raw, re.S)
    return json.loads(match.group())

import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse

def crawl_all_internal_links(main_url, limit=5):
    visited = set()
    to_visit = [main_url]
    results = []

    base_domain = urlparse(main_url).netloc

    while to_visit and len(results) < limit:
        url = to_visit.pop(0)
        if url in visited:
            continue

        visited.add(url)

        try:
            resp = requests.get(url, timeout=5)
            if resp.status_code != 200:
                continue

            soup = BeautifulSoup(resp.text, "html.parser")

            for a in soup.find_all("a", href=True):
                href = a["href"]
                full_url = urljoin(url, href)

                if urlparse(full_url).netloc == base_domain and "/en/latest/" in full_url:
                    if full_url not in results:
                        results.append(full_url)
                        to_visit.append(full_url)

                        # 🔴 STOP EARLY
                        if len(results) >= limit:
                            break

        except Exception as e:
            print("Crawl error:", e)

    return results


def extract_page_content(url):
    try:
        resp = requests.get(url, timeout=10)
        soup = BeautifulSoup(resp.text, "html.parser")

        main_content = soup.find("main")
        if not main_content:
            return ""

        text = main_content.get_text(separator="\n")
        return text[:8000]  # limit for LLM
    except Exception as e:
        return ""

# ============================================================
# STREAMLIT UI
# ============================================================

st.title("📘 Agentic DeepWiki Dashboard")

# ---------------- SIDEBAR ----------------
with st.sidebar:
    st.header("DeepWiki")

    repo_url = st.text_input("Paste GitHub Repo URL")

    if st.button("Index Repository"):
        st.session_state.repo_url = repo_url
        st.session_state.run = True

    st.divider()
    page = st.radio("Navigate", ["Overview", "Architecture", "Personas", "System View",  "Vendor Comparison"])

    # PDF Export
    st.divider()
    st.subheader("Export")

    # NOTE: PDF works only after sections are generated
    if st.button("📥 Download Full Wiki (PDF)"):
        with st.spinner("Building documentation..."):
            sections = build_full_wiki_document(st.session_state)
            pdf_file = export_pdf(sections)

        with open(pdf_file, "rb") as f:
            st.download_button(
                label="⬇️ Click to Download PDF",
                data=f,
                file_name="deepwiki_document.pdf",
                mime="application/pdf"
            )

# ---------------- MAIN WORKFLOW ----------------

if "run" in st.session_state:

    with st.spinner("Cloning and analyzing repository..."):
        repo_path = clone_repo(st.session_state.repo_url)
        files = scan_files(repo_path)
        summary = analyze_files(files)
        facts = infer_facts(summary)

    main_col, toc_col = st.columns([4, 1])

    # ---------------- OVERVIEW ----------------
    if page == "Overview":

        relevant_files = get_relevant_files_for_page(page, summary)

        with main_col:

            # Relevant files panel
            with st.expander("📂 Relevant source files"):
                if relevant_files:
                    for f in relevant_files:
                        st.code(f.replace(repo_path + "/", ""), language="text")
                else:
                    st.write("No directly relevant files detected.")

            if "intro" not in st.session_state:
                with st.spinner("Generating vLLM introduction..."):
                    st.session_state.intro = intro_vllm_agent()

            st.markdown(st.session_state.intro)

        with toc_col:
            st.markdown("### On this page")
            st.write("- Purpose and Scope")
            st.write("- What This System Does")
            st.write("- Core System Architecture")
            st.write("- External Integrations")
            st.write("- Key Features & Capabilities")
            st.write("- Supported Models & Modes")
            st.write("- Hardware & Software Stack")
            st.write("- CLI & APIs")
            st.write("- Project Structure")
            st.write("- Getting Started")
            st.write("- Versioning & License")
        
        st.markdown("---")
        q = st.text_input("Ask about vLLM / Overview")
        if q:
            ans = contextual_chat("Overview", st.session_state.intro, q)
            st.markdown(ans)

    # ---------------- ARCHITECTURE ----------------
    elif page == "Architecture":

        relevant_files = get_relevant_files_for_page(page, summary)

        with main_col:

            with st.expander("📂 Relevant source files"):
                if relevant_files:
                    for f in relevant_files:
                        st.code(f.replace(repo_path + "/", ""), language="text")
                else:
                    st.write("No directly relevant files detected.")

            if "architecture" not in st.session_state:
                with st.spinner("Generating architecture documentation..."):
                    st.session_state.architecture = llm_architecture_reasoner(facts)

            st.markdown(st.session_state.architecture)

        with toc_col:
            st.markdown("### On this page")
            st.write("- Architecture Overview")
            st.write("- Core Components")
            st.write("- Lifecycle")
            st.write("- Performance")

        st.markdown("---")
        q = st.text_input("Ask about Architecture")
        if q:
            ans = contextual_chat("Architecture", st.session_state.architecture, q)
            st.markdown(ans)

    # ---------------- PERSONAS ----------------
    elif page == "Personas":

        relevant_files = get_relevant_files_for_page(page, summary)

        persona = st.selectbox("Select Persona", list(PERSONAS.keys()))
        pdata = PERSONAS[persona]
        cache_key = f"persona_{persona}"

        with main_col:

            with st.expander("📂 Relevant source files"):
                if relevant_files:
                    for f in relevant_files:
                        st.code(f.replace(repo_path + "/", ""), language="text")
                else:
                    st.write("No directly relevant files detected.")

            if cache_key not in st.session_state:
                with st.spinner(f"Generating {persona} view..."):
                    st.session_state[cache_key] = llm_persona_deepwiki(
                        persona, pdata, facts
                    )

            st.markdown(st.session_state[cache_key])

        with toc_col:
            st.markdown("### On this page")
            st.write("- Role Summary")
            st.write("- Architecture View")
            st.write("- Workflows")
            st.write("- Bottlenecks")

        st.markdown("---")
        q = st.text_input(f"Ask as {persona}")
        if q:
            ans = contextual_chat(persona, st.session_state[cache_key], q)
            st.markdown(ans)

    # ---------------- SYSTEM VIEW ----------------
    elif page == "System View":

        relevant_files = get_relevant_files_for_page(page, summary)

        with main_col:

            with st.expander("📂 Relevant source files"):
                if relevant_files:
                    for f in relevant_files:
                        st.code(f.replace(repo_path + "/", ""), language="text")
                else:
                    st.write("No directly relevant files detected.")

            if "system_view" not in st.session_state:
                with st.spinner("Generating system view..."):
                    st.session_state.system_view = llm_global_system_view()

            st.markdown(st.session_state.system_view)

        with toc_col:
            st.markdown("### On this page")
            st.write("- Persona Graph")
            st.write("- Collaboration")
            st.write("- Training Lifecycle")
            st.write("- Inference Lifecycle")

        st.markdown("---")
        q = st.text_input("Ask about System View")
        if q:
            ans = contextual_chat("System View", st.session_state.system_view, q)
            st.markdown(ans)
    
        # ---------------- VENDOR COMPARISON ----------------
    elif page == "Vendor Comparison":

        st.header("🧑‍💻 Sysadmin Platform Comparison")

        st.subheader("📚 Intel Gaudi Documentation Auto-Indexer")

        if st.button("🕸️ Auto-Extract All Habana Docs from Main Link"):
            with st.spinner("Crawling Habana documentation..."):
                main_url = "https://docs.habana.ai/en/latest/"
                links = crawl_all_internal_links(main_url, limit=10)

                st.write(f"🔗 Found {len(links)} pages")

                habana_docs = []

                for link in links:
                    content = extract_page_content(link)

                    if content.strip() == "":
                        continue

                    summary = llm.invoke([
                        HumanMessage(content=f"""
                        Explain this documentation page in DeepWiki style:

                        URL: {link}

                        Content:
                        {content}

                        Provide:
                        - Architecture overview
                        - Key components
                        - Purpose
                        - Where it fits in the Habana Gaudi stack
                        """)
                    ])

                    habana_docs.append({
                        "url": link,
                        "summary": summary.content
                    })

                st.session_state["habana_docs"] = habana_docs

                st.success("Habana documentation indexed successfully!")


        if "habana_docs" in st.session_state:
            st.markdown("## 📚 Extracted Habana Documentation")

            for doc in st.session_state["habana_docs"]:
                with st.expander(f"📄 {doc['url']}"):
                    st.markdown(doc["summary"])

        mode = st.radio(
            "Select Comparison Mode",
            ["Habana vs NVIDIA (Drivers)", "Current Repo vs TensorRT-LLM (Sysadmin Scoring)"]
        )

    # ------------------------------------------------
    # MODE 1: Driver Comparison (your existing one)
    # ------------------------------------------------
    if mode == "Habana vs NVIDIA (Drivers)":

        habana_url = "https://docs.habana.ai/en/latest/"
        nvidia_url = "https://docs.nvidia.com/datacenter/tesla/driver-installation-guide/index.html"

        if st.button("Run Vendor Evaluation"):

            with st.spinner("Fetching Habana documentation..."):
                habana_text = fetch_web_doc(habana_url)

            with st.spinner("Fetching NVIDIA documentation..."):
                nvidia_text = fetch_web_doc(nvidia_url)

            with st.spinner("Running Sysadmin evaluation agent..."):
                data, raw = llm_sysadmin_vendor_comparison(llm, habana_text, nvidia_text)
                driver_gaps = detect_driver_gaps(nvidia_text, habana_text)
                driver_gap_analysis = llm_driver_gap_analysis(llm, driver_gaps)

            # ================= LINK-LEVEL EXTRACTION =================
            with st.spinner("Extracting Habana driver sub-pages..."):
                habana_links = extract_links_from_page(
                    habana_url,
                    base_domain="https://docs.habana.ai",
                    limit=8
                )
                habana_link_summaries = fetch_and_summarize_links(llm, habana_links, "Habana")

            with st.spinner("Extracting NVIDIA driver sub-pages..."):
                nvidia_links = extract_links_from_page(
                    nvidia_url,
                    base_domain="https://docs.nvidia.com",
                    limit=8
                )
                nvidia_link_summaries = fetch_and_summarize_links(llm, nvidia_links, "NVIDIA")

            # ================= MAIN TABLE =================
            if data:
                df = pd.DataFrame(data["rows"])
                st.subheader("📊 Feature-wise Score Table")
                st.dataframe(df, use_container_width=True)

                st.subheader("🏁 Final Scores")
                col1, col2 = st.columns(2)
                col1.metric("NVIDIA Total", data["total"]["nvidia"])
                col2.metric("Habana Total", data["total"]["habana"])

                st.success(f"🏆 FINAL WINNER: {data['final_winner']}")
                st.subheader("📝 Executive Summary")
                st.write(data["summary"])
            else:
                st.subheader("Raw LLM Output (Debug)")
                st.text(raw)

        # ================= DRIVER GAP ANALYSIS =================
            st.subheader("❌ Habana Driver Gaps vs NVIDIA")
            for gap in driver_gap_analysis["gaps"]:
                with st.expander(f"🔻 {gap['category']} — Priority: {gap['priority']}"):
                    st.markdown(f"**What NVIDIA Has:** {gap['what_nvidia_has']}")
                    st.markdown(f"**Why It Matters:** {gap['why_it_matters']}")
                    st.markdown(f"**Operational Risk:** {gap['risk']}")
                    st.markdown(f"**Recommendation:** {gap['recommendation']}")

            st.subheader("🧠 Driver Gap Executive Summary")
            st.write(driver_gap_analysis["executive_summary"])

            # ================= LINK-LEVEL DEEPWIKI EXPLANATIONS =================
            st.subheader("📄 Habana Driver Docs – Page-by-Page DeepWiki")

            for page in habana_link_summaries:
                with st.expander(f"📘 {page['url']}"):
                    st.markdown(page["summary"])

            st.subheader("📄 NVIDIA Driver Docs – Page-by-Page DeepWiki")

            for page in nvidia_link_summaries:
                with st.expander(f"📗 {page['url']}"):
                    st.markdown(page["summary"])




    # ------------------------------------------------
    # MODE 2: CURRENT REPO vs TensorRT-LLM (SYSADMIN KPI)
    # ------------------------------------------------
    else:

        st.subheader("🏗️ Sysadmin Quantitative Platform Scoring")
        st.write("Comparing current repository against NVIDIA TensorRT-LLM")

        if st.button("Run Sysadmin Platform Scoring"):

            with st.spinner("Collecting repository metrics and readiness..."):
                result = sysadmin_repo_vs_trtllm_scoring(
                    st.session_state.repo_url,
                    files
                )

            df = pd.DataFrame(result["rows"])

            st.subheader("📊 Quantitative Sysadmin KPI Table")
            st.dataframe(df, use_container_width=True)

            st.subheader("🏁 Final Platform Scores")
            col1, col2 = st.columns(2)
            col1.metric("User Repo Total", result["total"]["user"])
            col2.metric("TensorRT-LLM Total", result["total"]["trtllm"])

            st.success(f"🏆 FINAL WINNER: {result['final_winner']}")

            st.subheader("📝 Sysadmin Executive Summary")
            st.write(result["summary"])

            st.subheader(" Missing Capabilities vs TensorRT-LLM")
            for gap in result["gap_analysis"]["gaps"]:
                with st.expander(f"🔻 {gap['category']} — Priority: {gap['priority']}"):
                    st.markdown(f"**What NVIDIA Has:** {gap['what_nvidia_has']}")
                    st.markdown(f"**Why It Matters:** {gap['why_it_matters']}")
                    st.markdown(f"**Operational Risk:** {gap['risk']}")
                    st.markdown(f"**Recommendation:** {gap['recommendation']}")

            st.subheader("🧠 Executive Gap Summary")
            st.write(result["gap_analysis"]["executive_summary"])


        
