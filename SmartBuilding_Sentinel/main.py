import threading
import time

from config import BUILDINGS
from server import run_server
from sensor import start_sensors


def main():
    # Le serveur asyncio tourne dans un thread dédié.
    server_thread = threading.Thread(target=run_server, daemon=True)
    server_thread.start()

    # Laisse le temps au serveur de démarrer.
    time.sleep(1)

    # Chaque capteur est ensuite lancé dans son propre thread.
    print(f"[MAIN] {len(BUILDINGS)} bâtiments simulés")
    start_sensors()

    print("\nSmartBuilding Sentinel est en fonctionnement.")
    print("Pour arrêter : Ctrl+C")
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\nArrêt demandé. Fermez également le dashboard si nécessaire.")


if __name__ == "__main__":
    main()
