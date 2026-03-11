# AutoApply AI Agent

**Intelligent Job Scraping, Matching & Application Automation**  
**Powered by LangChain Agent Framework + Modern Web UI**

Version 2.0 | February 2026

---

## 🎯 Overview

AutoApply AI Agent is a **LangChain-powered autonomous system** with a stunning **Neon Cyberpunk Web UI**. It uses GPT-4o to intelligently orchestrate job searching, scraping job listings from multiple UK job boards, performing AI-powered CV matching, generating tailored application materials, and delivering consolidated reports.

**🌟 NEW: Web Frontend!**
- 🎨 **Beautiful UI**: Neon Cyberpunk theme with glassmorphism
- 📊 **Interactive Dashboards**: Track applications and agent performance
- 🔍 **Job Search Interface**: Start searches with real-time progress
- 📈 **Analytics**: Monitor API usage, costs, and success rates
- 📱 **Responsive**: Works on desktop, tablet, and mobile

**What Makes This an "Agent":**
- 🧠 **AI Decision Making**: GPT-4o decides which tools to use and when
- 🔧 **Autonomous Tool Selection**: Agent chooses from 11 specialized tools dynamically
- 🎯 **Adaptive Execution**: Skips unnecessary steps based on results
- 💬 **Natural Language Control**: Execute custom tasks via plain English prompts

**Key Features:**
- 🔍 Automated job scraping from Reed, LinkedIn, Indeed, and Totaljobs
- 🤖 AI-powered matching using OpenAI embeddings (0-100 confidence score)
- 📝 Auto-generated cover letters and tailored CV variants for >75% matches
- 📊 Structured Excel reports with all job data
- ☁️ Google Drive integration for document storage
- 📧 Email digest with summary and top matches
- 🔒 Enterprise-grade security guardrails
- ⚡ **LangChain agent orchestration for intelligent execution**
- 🎨 **Modern Web UI with FastAPI backend + React frontend**

---

## 🏗️ Architecture

**Agent-Based System** (not traditional pipeline):

```
┌─────────────────────────────────┐
│   LangChain Agent (GPT-4o)      │ ← AI Decision Maker
│   • Analyzes task               │
│   • Selects tools                │
│   • Executes autonomously        │
└─────────────┬───────────────────┘
              │
    ┌─────────┴─────────┐
    │   Tool Selection   │
    └─────────┬─────────┘
              │
   ┌──────────┼──────────────┐
   │          │              │
   ▼          ▼              ▼
[Scraper] [Matcher] [Generator] [Excel] [Email]
  Tools     Tool      Tool      Tool    Tool
```

Unlike traditional pipelines, the **agent decides** which tools to use based on results. For example, if no high-confidence matches are found, it skips document generation automatically.

## 🚀 Quick Start

### Prerequisites

- Python 3.11+
- OpenAI API key (required for agent + embeddings + generation)
- Gmail account (for SMTP email)
- Google Drive API credentials (Phase 2, optional)

### Installation

1. **Clone the repository:**
```bash
git clone <repository-url>
cd ai-job-analysis
```

2. **Create and activate virtual environment:**
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. **Install dependencies (includes LangChain):**
```bash
pip install -r requirements.txt
playwright install  # Install browser binaries
```

4. **Set up environment variables:**
```bash
cp .env.example .env
# Edit .env and add your OpenAI API key
```

5. **Customize your CV:**
```bash
# Edit sample_cv.txt with your actual work experience, skills, education
```

6. **Configure job search preferences:**
```bash
# Edit config/scraper_config.yaml to set keywords and locations
```

---

## 🎮 Usage

### 🌐 Web Interface (Recommended)

**Quick Start:**
```bash
# One command to start both backend and frontend
./start.sh
```

Then open http://localhost:3000 in your browser!

**Features:**
- 📊 **Dashboard**: Overview of jobs, applications, and statistics
- 📈 **Agent Analytics**: Performance metrics, API usage, costs
- 🔍 **Job Search**: Start new searches with custom parameters
- 📋 **Applications**: Manage jobs, filter, update status

**Manual Start:**
```bash
# Terminal 1: Start backend API
source venv/bin/activate
python -m uvicorn src.api.main:app --reload

# Terminal 2: Start frontend
cd frontend
npm run dev
```

See [QUICKSTART.md](QUICKSTART.md) for detailed instructions.

### 🖥️ Command Line (CLI)

### Run Once (Development/Testing)

```bash
python -m src.main
```

The agent will:
1. Analyze the task
2. Select appropriate tools
3. Execute job search pipeline
4. Report results

**Expected output:**
```
🧠 Agent analyzing task...
🔧 Tool selected: scrape_all_jobs_tool
✓ Scraped 47 jobs from all boards
🔧 Tool selected: deduplicate_jobs_tool
✓ 32 unique jobs (15 duplicates removed)
🔧 Tool selected: match_jobs_tool
✓ 12 jobs matched (score > 60%)
🔧 Tool selected: generate_documents_tool
✓ Generated 4 cover letters + CVs
🔧 Tool selected: build_excel_tool
✓ Excel report: output/jobs_20260226_143022.xlsx
🔧 Tool selected: send_email_digest_tool
✓ Email sent successfully
```

### Run on Schedule (Production)

```bash
python -m src.main --schedule
```

Runs agent every 8 hours automatically.

### Run Custom Task

```python
from src.agents.orchestrator import AutoApplyAgent

agent = AutoApplyAgent()
result = await agent.run_custom_task(
    "Search only Reed for Senior Python jobs in Manchester, skip LinkedIn"
)
```

The agent will interpret your natural language instruction and execute accordingly.

6. **Add your CV:**
```bash
# Place your CV at the path specified in .env (CV_PATH)
# Supported format: .txt (plain text)
```

### Running the Agent

**Single run (for testing):**
```bash
python -m src.main
```

**Scheduled runs (every 8 hours):**
```bash
# Edit src/main.py to uncomment scheduler mode
python -m src.main
```

---

## 📁 Project Structure

```
ai-job-analysis/
├── src/
│   ├── main.py                    # Main orchestration and scheduler
│   ├── config/
│   │   ├── settings.py            # Configuration management
│   │   └── guardrails.py          # Security policy enforcement
│   ├── scrapers/
│   │   ├── base_scraper.py        # Base scraper interface
│   │   ├── reed_scraper.py        # Reed.co.uk scraper (Phase 1)
│   │   ├── linkedin_scraper.py    # LinkedIn Jobs (Phase 2)
│   │   ├── indeed_scraper.py      # Indeed UK (Phase 2)
│   │   └── totaljobs_scraper.py   # Totaljobs (Phase 3)
│   ├── matching/
│   │   ├── embedding_engine.py    # OpenAI embeddings
│   │   └── matcher.py             # Matching algorithm
│   ├── generation/
│   │   ├── cover_letter_generator.py  # LLM-powered cover letters
│   │   └── cv_tailor.py               # CV variant generation
│   ├── storage/
│   │   ├── deduplication.py       # SQLite job deduplication
│   │   ├── excel_builder.py       # Excel report generation
│   │   └── google_drive.py        # Google Drive integration
│   ├── notification/
│   │   └── email_digest.py        # Email digest sender
│   └── utils/
│       ├── logging_config.py      # Structured logging setup
│       └── rate_limiter.py        # Rate limiting & retry logic
├── tests/
│   ├── unit/                      # Unit tests (UT-01 through UT-12)
│   ├── integration/               # Integration tests (IT-01 through IT-04)
│   └── fixtures/                  # Test data and fixtures
├── config/
│   ├── scraper_config.yaml        # Job board configuration
│   └── cover_letter_template.jinja2  # Cover letter template
├── data/                          # SQLite database (created at runtime)
├── logs/                          # Application logs (created at runtime)
├── output/                        # Excel reports (created at runtime)
├── requirements.txt               # Python dependencies
├── .env.example                   # Environment variables template
└── README.md                      # This file
```

---

## ⚙️ Configuration

### Environment Variables

All sensitive configuration is stored in `.env`:

| Variable | Description | Required |
|----------|-------------|----------|
| `OPENAI_API_KEY` | OpenAI API key for embeddings & generation | ✅ Yes |
| `ANTHROPIC_API_KEY` | Anthropic API key (optional, for Claude) | ❌ No |
| `SENDER_EMAIL` | Gmail address for sending emails | ✅ Yes |
| `RECIPIENT_EMAIL` | Your email address (receives digests) | ✅ Yes |
| `EMAIL_PASSWORD` | Gmail app-specific password | ✅ Yes |
| `CV_PATH` | Path to your CV file | ✅ Yes |

### Scraper Configuration

Edit `config/scraper_config.yaml` to customize:
- Search keywords
- Target locations
- Max results per board
- Delay ranges (for rate limiting)

---

## 🔒 Security Guardrails

AutoApply enforces **strict security policies** to prevent unauthorized actions:

### ✅ What the Agent CAN Do:
- Read job listings from public job boards
- Read your CV from the configured path
- Write Excel files to the output directory
- Create documents and upload to Google Drive
- Send emails to YOUR configured email address only
- Write structured logs

### ❌ What the Agent CANNOT Do:
- Send emails to any address other than yours
- Auto-submit job applications (forbidden in current version)
- Access files outside designated directories
- Execute shell commands from scraped data
- Exceed token budget limits
- Retry failed actions more than 3 times

**All violations are logged and blocked immediately.**

---

## 📊 Excel Report Format

Each run generates an Excel file with the following columns:

| Column | Description |
|--------|-------------|
| Serial No. | Auto-incrementing ID |
| Job Title | Position title |
| Company | Employer name |
| Job Board | Source (Reed, LinkedIn, etc.) |
| Status | Default: "New" (user can update) |
| Location | Job location / remote flag |
| Date Found | Timestamp of scrape |
| Salary | Salary range or "Not listed" |
| Job URL | Direct link to posting |
| Google Drive Link | Link to generated docs (if >75%) |
| Confidence Score | AI match score (0-100) |
| Key Match Factors | Top 3 matching reasons |

---

## 🧪 Testing

### Running Tests

```bash
# Install test dependencies
pip install -r requirements-dev.txt

# Run all tests
pytest

# Run unit tests only
pytest tests/unit/

# Run integration tests
pytest tests/integration/

# Run with coverage
pytest --cov=src --cov-report=html
```

### Test Coverage

The project includes comprehensive tests covering:
- **Unit Tests (UT-01 to UT-12):** Individual component testing
- **Integration Tests (IT-01 to IT-04):** End-to-end pipeline testing
- **Guardrail Tests:** Security policy enforcement

Target: **>80% code coverage**

---

## 📈 Phased Delivery

### Phase 1 - MVP (Weeks 1-3) ✅
- [x] Scheduler with 8-hour cycles
- [x] Reed.co.uk scraper
- [x] SQLite deduplication
- [x] AI matching engine
- [x] Excel report generation
- [x] Email digest
- [x] Security guardrails
- [x] Structured logging

### Phase 2 - Document Generation (Weeks 4-6) 🚧
- [ ] LinkedIn + Indeed scrapers
- [ ] Cover letter generation (LLM)
- [ ] CV tailoring agent
- [ ] Google Drive integration
- [ ] Enhanced email with top 5 jobs

### Phase 3 - Hardening (Weeks 7-9) 📅
- [ ] Totaljobs scraper
- [ ] Monitoring dashboard
- [ ] Advanced guardrails
- [ ] Regression test suite
- [ ] 30-day reliability measurement

---

## 🛠️ Technology Stack

| Layer | Technology | Purpose |
|-------|-----------|---------|
| Language | Python 3.11+ | Primary language |
| Scheduling | APScheduler | 8-hour cron triggers |
| Scraping | Playwright + BeautifulSoup | Job board scraping |
| AI Embeddings | OpenAI text-embedding-3-large | Semantic matching |
| LLM | GPT-4o / Claude Opus 4 | Cover letter generation |
| Excel | openpyxl | Report generation |
| Documents | python-docx | Word document creation |
| Storage | SQLite + SQLAlchemy | Deduplication database |
| Email | smtplib + SSL | Secure email delivery |
| Config | PyYAML + python-dotenv | Configuration management |
| Logging | structlog | JSON structured logging |
| Testing | pytest + pytest-asyncio | Test framework |

---

## 📧 Email Digest Format

Each run sends an email containing:

1. **Summary Statistics:**
   - Total jobs scraped
   - Jobs >50% match
   - Jobs >75% match
   - Documents created

2. **Top 5 Highest-Confidence Matches** (table with score, title, company, location)

3. **Failed Boards** (if any boards encountered errors)

4. **Excel Attachment** with full results

---

## 🐛 Troubleshooting

### Common Issues

**Issue: "GuardrailViolationError: unauthorized file access"**
- **Solution:** Ensure CV_PATH points to a valid file and is within allowed directories

**Issue: "No jobs found"**
- **Solution:** Check scraper_config.yaml for correct keywords/locations; verify job boards are accessible

**Issue: "Token budget exceeded"**
- **Solution:** Reduce number of jobs or increase MAX_TOKENS_PER_RUN in settings

**Issue: "Email not sending"**
- **Solution:** Verify SMTP credentials; use app-specific password for Gmail

### Logging

All logs are stored in `logs/autoapply_YYYYMMDD.log` with JSON formatting.

Sensitive data (emails, API keys) is automatically masked in logs.

---

## � Documentation

- **[QUICKSTART.md](QUICKSTART.md)** - Get started with backend + frontend in 5 minutes
- **[FRONTEND_SUMMARY.md](FRONTEND_SUMMARY.md)** - Overview of what's been implemented
- **[FRONTEND_DOCUMENTATION.md](FRONTEND_DOCUMENTATION.md)** - Complete frontend guide + roadmap
- **[frontend/README.md](frontend/README.md)** - Frontend developer guide
- **[ARCHITECTURE.md](ARCHITECTURE.md)** - System architecture and design
- **[DEVELOPMENT.md](DEVELOPMENT.md)** - Development guide for contributors
- **[SECURITY.md](SECURITY.md)** - Security best practices and guardrails

---

## �🔮 Future Roadmap

- **Multi-profile support:** Separate CVs for different roles
- **Salary intelligence:** Integration with Glassdoor API
- **Application tracking CRM:** Web-based dashboard
- **Auto-application feature:** (Human-in-the-loop with explicit confirmation)
- **Interview prep generation:** Tailored prep guides
- **Slack/Telegram alerts:** Real-time notifications for >90% matches

---

## 📄 License

Proprietary - Confidential

---

## 👤 Author

**Rishabh**  
Product Owner & Developer

---

## 📞 Support

For issues or questions, please check the logs first, then review the troubleshooting section.

---

**Note:** This agent is designed to assist with job searching, not to replace human judgment. Always review generated cover letters and CV variants before submitting applications.
