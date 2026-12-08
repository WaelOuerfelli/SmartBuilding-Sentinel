import asyncio
import json
import os
import time
from concurrent.futures import ProcessPoolExecutor

from config import (HOST, PORT, DASHBOARD_FILE, STATUS_FILE,
                    MAX_WORKERS, MAX_MEASUREMENTS)
from detector import analyze_measurement
from incident_manager import IncidentManager

REQUIRED_FIELDS = ["sensor_id", "building", "floor", "room",
                   "zone", "type", "value", "timestamp"]


class IoTServer:
    def __init__(self):
        self.manager = IncidentManager()
        self.executor = ProcessPoolExecutor(max_workers=MAX_WORKERS)
        self.measurements = []       # dernières mesures (liste limitée)
        self.latest = {}             # dernière mesure de chaque capteur
        self.total_measurements = 0
        self.total_anomalies = 0
        self.last_save = 0

    async def handle_client(self, reader, writer):
        try:
            line = await reader.readline()
            if not line:
                return

            measurement = json.loads(line.decode("utf-8"))
            for field in REQUIRED_FIELDS:
                if field not in measurement:
                    raise KeyError(field)

            # Le calcul de détection est délégué à un processus.
            loop = asyncio.get_running_loop()
            result = await loop.run_in_executor(
                self.executor, analyze_measurement, measurement
            )

            # Synchronisation : tout ce qui suit est exécuté par la seule
            # boucle asyncio, sans await : aucune modification n'est
            # interrompue, donc pas besoin de Lock.
            self.total_measurements += 1
            if result["anomaly"]:
                self.total_anomalies += 1
            self.measurements.append(result)
            self.measurements = self.measurements[-MAX_MEASUREMENTS:]
            self.latest[result["sensor_id"]] = result
            self.apply_status_changes()
            self.manager.process_result(result)
            self.save_dashboard_data()

        except (json.JSONDecodeError, KeyError, ValueError) as error:
            print(f"[ERREUR] Message invalide : {error}")
        finally:
            writer.close()
            await writer.wait_closed()

    def apply_status_changes(self):
        """Applique les changements de statut demandés depuis le dashboard.

        Le dashboard n'écrit jamais dans le fichier du serveur : il dépose
        ses demandes dans STATUS_FILE, et seul le serveur modifie les incidents.
        """
        if not os.path.exists(STATUS_FILE):
            return
        try:
            # Renommage atomique : on "réserve" le fichier avant de le lire.
            os.replace(STATUS_FILE, STATUS_FILE + ".work")
            with open(STATUS_FILE + ".work", "r", encoding="utf-8") as file:
                changes = json.load(file)
            os.remove(STATUS_FILE + ".work")
        except (OSError, json.JSONDecodeError):
            return
        for incident_id, status in changes.items():
            self.manager.change_status(incident_id, status)
        self.save_dashboard_data(force=True)

    def save_dashboard_data(self, force=False):
        """Le dashboard Streamlit lit ce fichier JSON."""
        # Au plus une écriture par seconde (beaucoup de capteurs).
        if not force and time.time() - self.last_save < 1:
            return
        self.last_save = time.time()

        data = {
            "stats": {
                "total_measurements": self.total_measurements,
                "total_anomalies": self.total_anomalies,
            },
            "latest": list(self.latest.values()),
            "measurements": self.measurements,
            "incidents": self.manager.get_all(),
        }
        # Écriture atomique : le dashboard ne lit jamais un fichier à moitié écrit.
        temp_file = DASHBOARD_FILE + ".tmp"
        try:
            with open(temp_file, "w", encoding="utf-8") as file:
                json.dump(data, file, ensure_ascii=False)
            os.replace(temp_file, DASHBOARD_FILE)
        except PermissionError:
            pass  # (Windows) fichier en cours de lecture : réessai à la prochaine mesure

    async def start(self):
        server = await asyncio.start_server(
            self.handle_client, HOST, PORT
        )
        print(f"[SERVEUR] En écoute sur {HOST}:{PORT} ({MAX_WORKERS} processus de calcul)")
        async with server:
            await server.serve_forever()


def run_server():
    app = IoTServer()
    # Repart d'un état propre à chaque lancement.
    if os.path.exists(STATUS_FILE):
        os.remove(STATUS_FILE)
    app.save_dashboard_data(force=True)
    try:
        asyncio.run(app.start())
    except KeyboardInterrupt:
        print("\n[ARRET] Serveur arrêté.")
    finally:
        app.executor.shutdown(wait=True)
