"""Configuration centrale : tous les paramètres sont modifiables ici."""

# --- Réseau -----------------------------------------------------------
HOST = "127.0.0.1"
PORT = 5050

# --- Simulation -------------------------------------------------------
SENSOR_INTERVAL = 3          # secondes entre deux mesures d'un capteur
ANOMALY_PROBABILITY = 0.02   # ~2 % des mesures sont anormales

# --- Calcul parallèle -------------------------------------------------
# au maximum 5 dans cette première version.
MAX_WORKERS = 5

# --- Fichiers échangés avec le dashboard ------------------------------
DASHBOARD_FILE = "dashboard_data.json"   # écrit par le serveur
STATUS_FILE = "status_changes.json"      # écrit par le dashboard
MAX_MEASUREMENTS = 100                   # dernières mesures conservées

# --- Seuils : minimum / maximum normaux par type de capteur -----------
# Capteurs binaires (fumée, fuite d'eau) : 0 = normal, 1 = détection.
LIMITS = {
    "temperature": {"min": 18,  "max": 30,   "unit": "°C"},
    "humidity":    {"min": 30,  "max": 70,   "unit": "%"},
    "energy":      {"min": 0.5, "max": 8,    "unit": "kW"},
    "air_quality": {"min": 0,   "max": 100,  "unit": "AQI"},
    "co2":         {"min": 350, "max": 1000, "unit": "ppm"},
    "smoke":       {"min": 0,   "max": 0,    "unit": ""},
    "water_leak":  {"min": 0,   "max": 0,    "unit": ""},
}

# Une détection positive de ces capteurs donne directement la priorité Haute.
SECURITY_TYPES = ["smoke", "water_leak"]

# Seuils de priorité sur le score de risque (0 à 100).
PRIORITY_MEDIUM = 20   # score >= 20 -> Moyenne
PRIORITY_HIGH = 50     # score >= 50 -> Haute

# Codes courts utilisés pour construire les identifiants de capteurs.
SENSOR_CODES = {
    "temperature": "TEMP", "humidity": "HUM", "energy": "NRG",
    "air_quality": "AIR", "co2": "CO2", "smoke": "SMK", "water_leak": "WTR",
}

# --- Bâtiments > étages > salles > types de capteurs ------------------
# Pour ajouter un bâtiment, un étage, une salle ou un capteur :
# il suffit de modifier ce dictionnaire.
BASE = ["temperature", "humidity", "energy", "air_quality", "co2"]

BUILDINGS = {
    "Administration": {
        "Étage 1": {
            "Bureau du directeur": BASE + ["smoke"],
            "Bureau des ressources humaines": BASE + ["smoke"],
            "Salle de réunion": BASE,
            "Couloir": ["temperature", "smoke"],
            "Toilettes": ["humidity", "water_leak"],
            "Salle informatique": BASE + ["smoke"],
        },
        "Étage 2": {
            "Bureaux administratifs": BASE + ["smoke"],
            "Salle de réunion": BASE,
            "Couloir": ["temperature", "smoke"],
            "Toilettes": ["humidity", "water_leak"],
            "Local technique": ["temperature", "energy", "smoke", "water_leak"],
        },
    },
    "Enseignement": {
        "Étage 1": {
            "Salle de cours 1": BASE,
            "Salle de cours 2": BASE,
            "Laboratoire": BASE + ["smoke"],
            "Couloir": ["temperature", "smoke"],
            "Toilettes": ["humidity", "water_leak"],
        },
        "Étage 2": {
            "Salle de cours 3": BASE,
            "Bibliothèque": BASE + ["smoke"],
            "Couloir": ["temperature", "smoke"],
            "Toilettes": ["humidity", "water_leak"],
        },
    },
    "Technique": {
        "Rez-de-chaussée": {
            "Salle serveurs": BASE + ["smoke"],
            "Local électrique": ["temperature", "energy", "smoke"],
            "Atelier": BASE + ["smoke"],
            "Entrepôt": ["temperature", "humidity", "smoke", "water_leak"],
            "Couloir": ["temperature", "smoke"],
        },
    },
}
