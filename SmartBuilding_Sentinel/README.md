# SmartBuilding Sentinel

Projet pédagogique : système distribué simulé de surveillance énergétique et environnementale de plusieurs bâtiments, avec détection parallèle des anomalies et gestion des incidents.

## 1. Prérequis
- Python 3.10 ou plus récent
- pip

## 2. Installation (Windows)

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

## 3. Lancement

Terminal 1 — serveur + capteurs :

```bash
python main.py
```

Terminal 2 — tableau de bord :

```bash
streamlit run dashboard.py
```

## 4. Fichiers
| Fichier | Rôle |
|---|---|
| `config.py` | Réseau, bâtiments/étages/salles, capteurs par salle, seuils min/max, priorités, nombre de workers |
| `sensor.py` | Construit les capteurs depuis la configuration, 1 thread par capteur, envoi TCP |
| `server.py` | Serveur `asyncio`, délègue l'analyse à `ProcessPoolExecutor`, sauvegarde le JSON |
| `detector.py` | `analyze_measurement` : direction, écart, score de risque, priorité |
| `incident_manager.py` | Un incident par capteur, mis à jour si l'anomalie se répète |
| `dashboard.py` | Streamlit : vue générale, bâtiments, anomalies, incidents |

## 5. Capteurs et anomalies
7 types : température, humidité, énergie, qualité de l'air, CO₂, fumée, fuite d'eau.
Environ 5 % des mesures sont anormales (anomalie **haute** au-dessus du maximum, **basse** sous le minimum).
Fumée et fuite d'eau sont binaires (0/1) : une détection donne directement la priorité **Haute**.

Calcul dans `detector.py` :
- `deviation` = distance au seuil dépassé
- `risk_score` = `deviation / (max - min) * 100` (plafonné à 100)
- priorité : Faible (< 20), Moyenne (>= 20), Haute (>= 50) — réglable dans `config.py`

## 6. Concepts démontrés
- `threading` : un thread par capteur (environ 100 capteurs).
- TCP : une connexion courte par mesure, message JSON terminé par `\n`.
- `asyncio` : `handle_client` est une coroutine, `await reader.readline()` ne bloque pas la boucle.
- `ProcessPoolExecutor` : 3 à 4 workers (selon `os.cpu_count()`), via `await loop.run_in_executor(...)`.
  Chaque résultat contient `worker_pid` : le dashboard montre quels processus ont travaillé.
  Les calculs restent légers ici : le multiprocessing sert surtout à illustrer le parallélisme.

## 7. Synchronisation
- Mesures et incidents ne sont modifiés que par la boucle `asyncio` du serveur, sans `await` pendant la modification : **aucun Lock nécessaire**.
- Le fichier JSON est écrit de façon **atomique** (fichier temporaire puis `os.replace`) : le dashboard ne lit jamais un fichier partiel.
- Le dashboard n'écrit pas dans les incidents : il dépose ses demandes de changement de statut dans `status_changes.json`, et c'est le serveur qui les applique (sinon le serveur écraserait la modification à la mesure suivante).

## 8. Arrêt
Ctrl+C dans chaque terminal.
