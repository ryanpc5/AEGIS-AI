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
# AEGIS internet research configuration

RESEARCH_TIMEOUT = 15

MAX_EXTRACTED_CHARACTERS = 50000

MAX_OBSERVATIONS_PER_PAGE = 10

MIN_OBSERVATION_LENGTH = 60

MAX_OBSERVATION_LENGTH = 700

RESEARCH_COOLDOWN_SECONDS = 10

RESEARCH_USER_AGENT = (
    "AEGIS-AI/1.0 Educational Research"
)

SOURCE_WEIGHTS = {
    "nasa.gov": 0.85,
    "who.int": 0.85,
    "un.org": 0.80,
    "energy.gov": 0.85,
    "epa.gov": 0.85,
    "unicef.org": 0.80
}

RESEARCH_SEEDS = {
    "Human health": [
        "https://www.who.int/health-topics"
    ],

    "Clean energy": [
        "https://www.energy.gov/"
    ],

    "Food security": [
        "https://www.un.org/"
    ],

    "Clean water": [
        "https://www.epa.gov/"
    ],

    "Education": [
        "https://www.unicef.org/education"
    ],

    "Environmental protection": [
        "https://www.epa.gov/"
    ],

    "Scientific advancement": [
        "https://www.nasa.gov/"
    ],

    "Disaster prevention": [
        "https://www.un.org/"
    ],

    "Human cooperation": [
        "https://www.un.org/"
    ]
}

# STEP 8 AUTONOMY CONFIGURATION

AUTONOMY_MAX_CYCLES = 5

AUTONOMY_MAX_DAILY_CYCLES = 20

AUTONOMY_MAX_SESSION_SECONDS = 300

AUTONOMY_CYCLE_INTERVAL = 10

AUTONOMY_HISTORY_LIMIT = 10000

MISSION_WEIGHTS = {
    "Human health": 100,
    "Clean water": 100,
    "Food security": 100,
    "Disaster prevention": 95,
    "Clean energy": 95,
    "Environmental protection": 95,
    "Education": 90,
    "Scientific advancement": 90,
    "Human cooperation": 90
}
