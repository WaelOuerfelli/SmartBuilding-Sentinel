import json
import random
import socket
import threading
import time

from config import (HOST, PORT, BUILDINGS, LIMITS, SENSOR_CODES,
                    SENSOR_INTERVAL, ANOMALY_PROBABILITY)


def create_sensors():
    """Parcourt la configuration et construit la liste des capteurs."""
    sensors = []
    for b, (building, floors) in enumerate(BUILDINGS.items(), start=1):
        for f, (floor, rooms) in enumerate(floors.items(), start=1):
            for r, (room, sensor_types) in enumerate(rooms.items(), start=1):
                for sensor_type in sensor_types:
                    sensors.append({
                        "sensor_id": f"B{b}-F{f}-R{r:02d}-{SENSOR_CODES[sensor_type]}",
                        "building": building,
                        "floor": floor,
                        "room": room,
                        "zone": f"{building}-{floor}-{room}",
                        "type": sensor_type,
                    })
    return sensors


def generate_value(sensor_type):
    """Génère une valeur normale, avec parfois une anomalie haute ou basse."""
    minimum = LIMITS[sensor_type]["min"]
    maximum = LIMITS[sensor_type]["max"]
    span = maximum - minimum
    anomaly = random.random() < ANOMALY_PROBABILITY

    # Capteur binaire (fumée, fuite d'eau) : 0 = normal, 1 = détection.
    if span == 0:
        return 1 if anomaly else 0

    if anomaly:
        # Anomalie basse possible seulement si le minimum est supérieur à 0.
        if minimum > 0 and random.random() < 0.5:
            value = max(0, minimum - random.uniform(0.1, 0.5) * span)
        else:
            value = maximum + random.uniform(0.1, 0.5) * span
    else:
        # Valeur normale, prise au milieu de la plage autorisée.
        value = random.uniform(minimum + 0.2 * span, maximum - 0.2 * span)

    return round(value, 2)


def run_sensor(sensor):
    """Un thread représente un capteur virtuel."""
    # Décalage aléatoire pour que les capteurs n'envoient pas tous ensemble.
    time.sleep(random.uniform(0, SENSOR_INTERVAL))

    while True:
        message = {
            **sensor,
            "value": generate_value(sensor["type"]),
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
        }

        try:
            # Une connexion TCP courte par mesure : facile à comprendre.
            with socket.create_connection((HOST, PORT), timeout=3) as client:
                client.sendall((json.dumps(message) + "\n").encode("utf-8"))
        except OSError:
            print(f"[CAPTEUR] Serveur indisponible pour {sensor['sensor_id']}")

        time.sleep(SENSOR_INTERVAL)


def start_sensors():
    """Démarre tous les capteurs dans des threads séparés."""
    sensors = create_sensors()
    for sensor in sensors:
        thread = threading.Thread(target=run_sensor, args=(sensor,), daemon=True)
        thread.start()
    print(f"[CAPTEUR] {len(sensors)} capteurs démarrés (1 thread par capteur)")
