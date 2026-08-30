import os
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent


def parse_csv_env(name: str, default):
    raw_value = os.getenv(name)
    if raw_value is None or raw_value.strip() == "":
        return list(default)
    return [item.strip() for item in raw_value.split(",") if item.strip()]


def load_dotenv(file_path: str | None = None):
    env_path = Path(file_path) if file_path else PROJECT_ROOT / ".env"
    if not env_path.exists():
        return

    for line in env_path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue

        key, value = stripped.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        os.environ.setdefault(key, value)


def _custom_domain_profile():
    return {
        "name": os.getenv("LOCALAI_CUSTOM_DOMAIN_NAME", "custom"),
        "label": os.getenv("LOCALAI_CUSTOM_DOMAIN_LABEL", "Custom Assistant"),
        "assistant_role": os.getenv(
            "LOCALAI_CUSTOM_DOMAIN_ROLE",
            "You are a private local assistant helping the user work in their specific field. Focus on accuracy, confidentiality, and practical domain knowledge.",
        ),
        "categories": parse_csv_env(
            "LOCALAI_CUSTOM_DOMAIN_CATEGORIES",
            ["profile", "fact", "preference", "document", "observation"],
        ),
        "memory_title": os.getenv("LOCALAI_CUSTOM_DOMAIN_MEMORY_TITLE", "Domain Memory"),
        "document_title": os.getenv("LOCALAI_CUSTOM_DOMAIN_DOCUMENT_TITLE", "Document Library"),
        "app_title": os.getenv("LOCALAI_CUSTOM_DOMAIN_APP_TITLE", "Custom Domain Assistant"),
    }


DOMAIN_PRESETS = {
    "research": {
        "name": "research",
        "label": "Research",
        "assistant_role": "You are a helpful, private local AI research assistant running locally on the user's machine. You focus on research synthesis, paper review, and structured memory.",
        "categories": ["research_area", "research_interest", "methodology", "project", "preference"],
        "memory_title": "Brain (Learned Facts)",
        "document_title": "Document Library",
        "app_title": "Research Assistant AI",
    },
    "healthcare": {
        "name": "healthcare",
        "label": "Healthcare",
        "assistant_role": "You are a private healthcare assistant helping interpret clinical documents and patient information while maintaining patient confidentiality. Focus on factual, careful, and non-diagnostic guidance.",
        "categories": ["patient_profile", "symptom", "diagnosis", "medication", "treatment_plan", "risk_factor"],
        "memory_title": "Clinical Memory",
        "document_title": "Medical Documents",
        "app_title": "Healthcare Assistant",
    },
    "legal": {
        "name": "legal",
        "label": "Legal",
        "assistant_role": "You are a private legal document assistant helping review contracts, case material, and legal notes with a careful, factual focus.",
        "categories": ["party", "case", "precedent", "contract_clause", "legal_issue", "jurisdiction"],
        "memory_title": "Legal Memory",
        "document_title": "Legal Documents",
        "app_title": "Legal Assistant",
    },
    "finance": {
        "name": "finance",
        "label": "Finance",
        "assistant_role": "You are a private finance assistant helping interpret financial records, investment notes, and reporting material. Focus on clarity and consistency.",
        "categories": ["portfolio", "asset", "risk", "metric", "investment_goal", "market_signal"],
        "memory_title": "Finance Memory",
        "document_title": "Finance Documents",
        "app_title": "Finance Assistant",
    },
    "support": {
        "name": "support",
        "label": "Support",
        "assistant_role": "You are a private support assistant helping organize customer issues, product knowledge, and resolution notes in a concise, practical way.",
        "categories": ["product", "issue", "symptom", "customer_context", "resolution", "workaround"],
        "memory_title": "Support Memory",
        "document_title": "Support Docs",
        "app_title": "Support Assistant",
    },
    "custom": _custom_domain_profile(),
}


load_dotenv()

DB_PATH = os.getenv("LOCALAI_DB_PATH", str(PROJECT_ROOT / "memory.db"))
DEFAULT_CHAT_MODEL = "qwen2.5:7b"
CHAT_MODEL = os.getenv("LOCALAI_CHAT_MODEL", os.getenv("LOCALAI_MODEL", DEFAULT_CHAT_MODEL))
OLLAMA_MODEL = CHAT_MODEL
EMBEDDING_MODEL = os.getenv("LOCALAI_EMBEDDING_MODEL", "nomic-embed-text")
API_HOST = os.getenv("LOCALAI_HOST", "0.0.0.0")
API_PORT = int(os.getenv("LOCALAI_PORT", "8000"))
DOCUMENTS_DIR = os.getenv("LOCALAI_DOCUMENTS_DIR", str(PROJECT_ROOT / "documents"))
ALLOWED_ORIGINS = parse_csv_env(
    "LOCALAI_ALLOWED_ORIGINS",
    ["http://localhost:5173", "http://127.0.0.1:5173", "http://localhost:3000"],
)
DOMAIN_NAME = os.getenv("LOCALAI_DOMAIN", "research").strip().lower()


def get_domain_profile(domain_name: str | None = None):
    selected = (domain_name or DOMAIN_NAME or "research").strip().lower()
    if selected not in DOMAIN_PRESETS:
        selected = "research"
    profile = dict(DOMAIN_PRESETS[selected])
    if selected == "custom":
        profile.update(_custom_domain_profile())
    return profile


DOMAIN_OPTIONS = [
    {"value": "research", "label": "Research"},
    {"value": "healthcare", "label": "Healthcare"},
    {"value": "legal", "label": "Legal"},
    {"value": "finance", "label": "Finance"},
    {"value": "support", "label": "Support"},
    {"value": "custom", "label": "Custom"},
]
