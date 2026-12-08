import json
import os
import time

import pandas as pd
import streamlit as st

from config import BUILDINGS, DASHBOARD_FILE, STATUS_FILE
from sensor import create_sensors

st.set_page_config(page_title="SmartBuilding Sentinel", layout="wide")
st.title("SmartBuilding Sentinel")
st.caption("Surveillance énergétique et environnementale simulée")

auto_refresh = st.sidebar.checkbox("Actualisation automatique (3 s)", value=True)

if not os.path.exists(DASHBOARD_FILE):
    st.info("En attente des premières mesures. Lancez d'abord : python main.py")
    st.stop()


def load_data():
    """Lecture du fichier JSON (réessai si le serveur vient de le remplacer)."""
    for _ in range(3):
        try:
            with open(DASHBOARD_FILE, "r", encoding="utf-8") as file:
                return json.load(file)
        except (OSError, json.JSONDecodeError):
            time.sleep(0.2)
    return None


def request_status_change(incident_id, status):
    """Dépose une demande de changement : seul le serveur modifie les incidents."""
    changes = {}
    if os.path.exists(STATUS_FILE):
        try:
            with open(STATUS_FILE, "r", encoding="utf-8") as file:
                changes = json.load(file)
        except (OSError, json.JSONDecodeError):
            changes = {}
    changes[incident_id] = status
    with open(STATUS_FILE + ".new", "w", encoding="utf-8") as file:
        json.dump(changes, file, ensure_ascii=False)
    os.replace(STATUS_FILE + ".new", STATUS_FILE)  # écriture atomique


data = load_data()
if data is None:
    st.warning("Lecture des données impossible pour le moment, actualisez la page.")
    st.stop()

stats = data.get("stats", {})
latest = data.get("latest", [])
measurements = data.get("measurements", [])
incidents = data.get("incidents", [])
active_incidents = [i for i in incidents if i["status"] != "Résolu"]

tab_overview, tab_buildings, tab_anomalies, tab_incidents = st.tabs(
    ["Vue générale", "Bâtiments", "Anomalies", "Incidents"]
)

# ---------------------------------------------------------------- Vue générale
with tab_overview:
    col1, col2, col3, col4, col5 = st.columns(5)
    col1.metric("Bâtiments", len(BUILDINGS))
    col2.metric("Capteurs", len(create_sensors()))
    col3.metric("Mesures reçues", stats.get("total_measurements", 0))
    col4.metric("Anomalies détectées", stats.get("total_anomalies", 0))
    col5.metric("Incidents actifs", len(active_incidents))

    left, right = st.columns(2)
    with left:
        st.subheader("Incidents actifs par priorité")
        if active_incidents:
            counts = pd.Series([i["priority"] for i in active_incidents]).value_counts()
            st.bar_chart(counts)
        else:
            st.write("Aucun incident actif.")
    with right:
        st.subheader("Anomalies récentes par type de capteur")
        recent = [m for m in measurements if m["anomaly"]]
        if recent:
            st.bar_chart(pd.Series([m["type"] for m in recent]).value_counts())
        else:
            st.write("Aucune anomalie récente.")

    if measurements:
        st.subheader("Processus de calcul utilisés")
        st.caption("Chaque mesure est analysée par un processus du ProcessPoolExecutor.")
        pids = pd.Series([m["worker_pid"] for m in measurements]).value_counts()
        st.bar_chart(pids.rename_axis("PID"))

# ---------------------------------------------------- Surveillance des bâtiments
with tab_buildings:
    if not latest:
        st.write("Aucune mesure reçue.")
    else:
        latest_df = pd.DataFrame(latest)
        building = st.selectbox("Bâtiment", list(BUILDINGS.keys()))
        for floor in BUILDINGS[building]:
            with st.expander(floor, expanded=True):
                floor_df = latest_df[(latest_df["building"] == building)
                                     & (latest_df["floor"] == floor)]
                if floor_df.empty:
                    st.write("Pas encore de mesures.")
                    continue
                for room, room_df in floor_df.groupby("room", sort=False):
                    st.markdown(f"**{room}**")
                    st.dataframe(
                        room_df[["sensor_id", "type", "value", "unit",
                                 "anomaly", "timestamp"]],
                        hide_index=True,
                    )

# ------------------------------------------------- Surveillance des anomalies
with tab_anomalies:
    anomalies = [m for m in measurements if m["anomaly"]]
    if anomalies:
        anomaly_df = pd.DataFrame(anomalies)
        st.dataframe(
            anomaly_df[["timestamp", "zone", "type", "value", "minimum",
                        "maximum", "direction", "deviation", "risk_score",
                        "priority"]].iloc[::-1],
            hide_index=True,
        )
    else:
        st.success("Aucune anomalie parmi les dernières mesures.")

    st.subheader("Dernières mesures")
    if measurements:
        df = pd.DataFrame(measurements)
        st.dataframe(
            df[["timestamp", "sensor_id", "zone", "type", "value",
                "anomaly"]].iloc[::-1],
            hide_index=True,
        )

# ------------------------------------------------------ Gestion des incidents
with tab_incidents:
    if incidents:
        incident_df = pd.DataFrame(incidents)
        st.dataframe(
            incident_df[["id", "zone", "description", "priority", "first_seen",
                         "last_seen", "count", "status"]],
            hide_index=True,
        )

        selected = st.selectbox("Incident à mettre à jour",
                                options=[i["id"] for i in incidents])
        new_status = st.selectbox("Nouvel état", ["Nouveau", "En cours", "Résolu"])
        if st.button("Mettre à jour l'état"):
            request_status_change(selected, new_status)
            st.success("Demande envoyée au serveur : visible à la prochaine actualisation.")
    else:
        st.success("Aucun incident détecté pour le moment.")

if auto_refresh:
    time.sleep(3)
    st.rerun()
