class IncidentManager:
    """Regroupe les anomalies par capteur (un incident par capteur)."""

    def __init__(self):
        self.incidents = {}

    def process_result(self, result):
        if not result["anomaly"]:
            return

        key = result["sensor_id"]
        incident = self.incidents.get(key)

        # Nouvel incident si aucun n'existe ou si le précédent est résolu.
        if incident is None or incident["status"] == "Résolu":
            incident = {
                "id": key,
                "sensor_id": result["sensor_id"],
                "building": result["building"],
                "floor": result["floor"],
                "room": result["room"],
                "zone": result["zone"],
                "type": result["type"],
                "status": "Nouveau",
                "first_seen": result["timestamp"],
                "count": 0,
            }
            self.incidents[key] = incident
            print(f'[INCIDENT] Nouveau : {key} ({result["zone"]})')

        # Une anomalie répétée met simplement à jour l'incident existant.
        incident["count"] += 1
        incident["last_seen"] = result["timestamp"]
        incident["last_value"] = result["value"]
        incident["direction"] = result["direction"]
        incident["risk_score"] = result["risk_score"]
        incident["priority"] = result["priority"]
        incident["description"] = self.describe(result)

    @staticmethod
    def describe(result):
        if result["direction"] == "high":
            limit_text = f'maximum : {result["maximum"]}'
            where = "au-dessus du seuil"
        else:
            limit_text = f'minimum : {result["minimum"]}'
            where = "sous le seuil"
        return (f'{result["type"]} = {result["value"]} {result["unit"]} '
                f'({where}, {limit_text})').replace("  ", " ")

    def change_status(self, incident_id, status):
        if incident_id in self.incidents:
            self.incidents[incident_id]["status"] = status

    def get_all(self):
        return list(self.incidents.values())
