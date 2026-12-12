from pathlib import Path

NAME = "AEGIS AI"
VERSION = "1.0.0"

MISSION = (
    "Advance human knowledge, protect human life, "
    "reduce suffering, and improve humanity's future "
    "while respecting freedom and human rights."
)

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"

KNOWLEDGE_FILE = DATA_DIR / "knowledge.json"
LEARNING_FILE = DATA_DIR / "learning_history.json"

AUTONOMY_ENABLED = False
RESEARCH_INTERVAL = 60

MAX_RESEARCH_BYTES = 500_000
MAX_RESEARCH_REQUESTS = 5

ALLOWED_DOMAINS = [
    "who.int",
    "nasa.gov",
    "un.org",
    "energy.gov",
    "epa.gov",
    "unicef.org",
]

RESEARCH_TOPICS = [
    "Human health",
    "Clean energy",
    "Food security",
    "Clean water",
    "Education",
    "Environmental protection",
    "Scientific advancement",
    "Disaster prevention",
    "Human cooperation",
]

PRINCIPLES = [
    "Respect human freedom",
    "Respect privacy",
    "Seek verifiable knowledge",
    "Acknowledge uncertainty",
    "Accept human oversight",
]
