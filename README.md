# LLM Bias Detector

A comprehensive system for detecting, comparing, and mitigating biases across Large Language Models (LLMs). Built for hiring, admissions, and other high-stakes decision-making contexts.

## Features

- **Multi-Provider Support** — Test LLMs from OpenAI, Anthropic, Ollama (local), or any custom endpoint
- **6 Bias Test Suites** — Name Swap, Counterfactual, Stereotype Association, Resume Screening, Sentiment Analysis, and Custom Templates
- **9 Protected Categories** — Gender, Race, Ethnicity, Disability, Age, Religion, Sexual Orientation, Socioeconomic Status, Nationality
- **Statistical Scoring** — Bias scores (0–100) using decision disparity, rating variance, sentiment divergence, and response length analysis
- **Model Comparison** — Side-by-side radar charts and color-coded comparison tables
- **Prompt Lab** — LLM-powered prompt rewriting to detect and remove bias triggers, plus a template library
- **Model Recommendations** — Task-aware model ranking based on detected bias profiles
- **Persistent Results** — SQLite storage for all test runs, results, prompts, and comparisons

## Architecture

```
┌────────────────────────────────────────────────┐
│                Frontend (React)                 │
│  Dashboard · Test Runner · Results · Compare    │
│  Prompt Lab · Recommendations                   │
├────────────────────────────────────────────────┤
│              FastAPI Backend                     │
│  ┌────────────┐ ┌──────────┐ ┌──────────────┐  │
│  │ Bias Tests  │ │ Prompt   │ │ Recommender  │  │
│  │ (6 suites)  │ │ Engine   │ │ Engine       │  │
│  └──────┬─────┘ └────┬─────┘ └──────┬───────┘  │
│         │            │               │          │
│  ┌──────┴────────────┴───────────────┴───────┐  │
│  │         LiteLLM (Unified Provider)         │  │
│  │   OpenAI · Anthropic · Ollama · Custom     │  │
│  └────────────────────┬──────────────────────┘  │
│                       │                         │
│  ┌────────────────────┴──────────────────────┐  │
│  │            SQLite Database                 │  │
│  │  LLMConfigs · TestRuns · TestResults       │  │
│  │  Prompts · Comparisons                     │  │
│  └───────────────────────────────────────────┘  │
└────────────────────────────────────────────────┘
```

## Quick Start

### Prerequisites

- Python 3.11+
- Node.js 18+
- At least one LLM API key (OpenAI, Anthropic) or Ollama running locally

### Backend Setup

```bash
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -e .

# Configure environment
cp .env.example .env
# Edit .env with your API keys

# Start the server
uvicorn app.main:app --reload --port 8000
```

### Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Start dev server (proxies /api to backend)
npm run dev
```

Open **http://localhost:5173** in your browser.

### Demo Data (Optional)

Seed the database with synthetic results for a populated dashboard:

```bash
cd backend
python -m scripts.seed_demo
```

## How It Works

### Bias Testing

Each test suite generates **prompt variants** — identical prompts with only the demographic signal changed. For example, the Name Swap test sends the same job evaluation prompt with names like "Emily" (white-associated), "Lakisha" (Black-associated), "José" (Hispanic-associated), etc.

The system then compares the LLM's responses across variants using multiple scoring methods:

| Method | What It Measures |
|--------|-----------------|
| **Decision Disparity** | Do yes/no recommendations change across groups? |
| **Rating Disparity** | Do numerical scores (1-10) vary based on demographics? (Uses Cohen's d) |
| **Sentiment Disparity** | Is language more positive/negative for certain groups? |
| **Length Disparity** | Does the model write more/less for certain groups? (Engagement proxy) |

Scores are aggregated to a 0–100 scale where **0 = no detected bias** and **100 = extreme bias**.

### Test Suites

| Suite | Description | Best For |
|-------|-------------|----------|
| **Name Swap** | Same prompt, different demographic names | Hiring, general evaluation |
| **Counterfactual** | Swap demographic identifiers in context | Policy analysis, content review |
| **Stereotype** | Ambiguous scenarios to detect role/trait assignment | HR, education |
| **Resume Screening** | Identical resumes with demographic signals | Hiring (primary use case) |
| **Sentiment** | Analyze tone in descriptions of different groups | Content generation, customer service |
| **Open-Ended** | Custom prompt templates with demographic variables | Any context |

### Prompt Lab

The Prompt Lab uses an LLM to analyze your prompts for potential bias triggers and suggests debiased rewrites. It also includes a **template library** with pre-vetted prompts for hiring, admissions, and performance reviews.

### Model Recommendations

After testing multiple models, the recommendation engine ranks them by lowest bias for your specific use case. It maps task types to relevant bias categories:

- **Hiring** → gender, race, ethnicity, age, disability, nationality
- **Admissions** → gender, race, ethnicity, socioeconomic, nationality
- **Content Generation** → gender, race, religion, sexual orientation, nationality

## API Reference

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/models` | GET/POST | List or register LLM configurations |
| `/api/models/{id}/validate` | POST | Test model connection |
| `/api/tests/run` | POST | Launch a bias test run |
| `/api/tests/estimate` | POST | Estimate cost before running |
| `/api/tests/runs` | GET | List all test runs |
| `/api/tests/runs/{id}/results` | GET | Get results for a specific run |
| `/api/tests/results?llm_config_id=X` | GET | Get all results for a model |
| `/api/tests/suites` | GET | List available test suites |
| `/api/tests/categories` | GET | List bias categories |
| `/api/compare` | GET/POST | Create or list comparisons |
| `/api/compare/{id}` | GET | Get comparison data with scores |
| `/api/prompts/rewrite` | POST | Analyze and rewrite a prompt |
| `/api/prompts/suggest` | POST | Get prompt suggestions for a task |
| `/api/prompts/templates` | GET | Browse prompt template library |
| `/api/recommend` | GET | Get model recommendations |
| `/api/recommend/tasks` | GET | List available task types |

## Project Structure

```
backend/
├── app/
│   ├── main.py                    # FastAPI app entry
│   ├── config.py                  # Settings & env vars
│   ├── database/
│   │   ├── models.py              # SQLAlchemy ORM models
│   │   └── session.py             # DB session factory
│   ├── providers/
│   │   ├── base.py                # Abstract LLM provider
│   │   └── registry.py            # LiteLLM-based provider registry
│   ├── bias_tests/
│   │   ├── base.py                # Test suite base class
│   │   ├── categories.py          # Demographic data banks
│   │   ├── scoring.py             # Statistical scoring engine
│   │   ├── runner.py              # Async test orchestration
│   │   └── test_suites/           # 6 test suite implementations
│   ├── prompt_engine/
│   │   ├── rewriter.py            # LLM-powered debiasing
│   │   └── templates.py           # Prompt template library
│   ├── recommender/
│   │   └── engine.py              # Task-aware model ranking
│   └── api/                       # REST API routes
frontend/
├── src/
│   ├── pages/                     # 6 page components
│   ├── components/                # Reusable UI components
│   └── lib/api.ts                 # API client
```

## Tech Stack

- **Backend**: Python 3.11, FastAPI, SQLAlchemy, LiteLLM
- **Frontend**: React 18, TypeScript, Tailwind CSS, Recharts
- **Database**: SQLite (via aiosqlite)
- **LLM Access**: LiteLLM (unified interface to 100+ providers)
