import os

from config import LIMITS, SECURITY_TYPES, PRIORITY_MEDIUM, PRIORITY_HIGH


def analyze_measurement(measurement):
    """
    Fonction exécutée par les processus de calcul.
    Elle doit rester indépendante pour être compatible avec multiprocessing.
    """
    sensor_type = measurement["type"]
    value = measurement["value"]
    minimum = LIMITS[sensor_type]["min"]
    maximum = LIMITS[sensor_type]["max"]

    # 1. Mesure normale ou anormale ? Dans quelle direction ?
    if value > maximum:
        deviation = value - maximum
        direction = "high"
    elif value < minimum:
        deviation = minimum - value
        direction = "low"
    else:
        deviation = 0
        direction = "normal"

    # 2. Score de risque : écart normalisé par l'étendue de la plage (0 à 100).
    span = maximum - minimum
    if direction == "normal":
        risk_score = 0.0
    elif span == 0:
        risk_score = 100.0          # capteur binaire : détection = risque max
    else:
        risk_score = min(100.0, deviation / span * 100)

    # 3. Priorité : règle spéciale pour la fumée et les fuites d'eau.
    if direction == "normal":
        priority = "Aucune"
    elif sensor_type in SECURITY_TYPES or risk_score >= PRIORITY_HIGH:
        priority = "Haute"
    elif risk_score >= PRIORITY_MEDIUM:
        priority = "Moyenne"
    else:
        priority = "Faible"

    return {
        **measurement,
        "anomaly": direction != "normal",
        "direction": direction,
        "deviation": round(deviation, 2),
        "risk_score": round(risk_score, 1),
        "priority": priority,
        "minimum": minimum,
        "maximum": maximum,
        "unit": LIMITS[sensor_type]["unit"],
        "worker_pid": os.getpid(),   # montre quel processus a fait le calcul
    }
