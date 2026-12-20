import os
import json
import time
import random
from common import make_client, publish_json, now

# paramètres donnés par docker-compose.yml
DEVICE_ID = os.getenv("DEVICE_ID", "temp-salon")
SENSOR_TYPE = os.getenv("SENSOR_TYPE", "temperature")
PERIOD = int(os.getenv("PERIOD", "5"))   # une mesure toutes les 5 secondes

# le capteur publie en brut : la passerelle nettoie ensuite
TELEMETRY_TOPIC = f"home/{DEVICE_ID}/raw"
SIM_TOPIC = f"home/{DEVICE_ID}/sim"   # pour forcer une valeur pendant la démonstration

# dernière valeur de chaque grandeur
value = {"temperature": 21.0, "motion": False, "open": False}


def on_connect(client, userdata, flags, reason_code, properties):
    print(f"[{DEVICE_ID}] connecté au broker ({reason_code})")
    client.subscribe(SIM_TOPIC)   # on écoute les valeurs forcées


def on_message(client, userdata, msg):
    # valeur forcée reçue sur le topic sim
    try:
        data = json.loads(msg.payload)
        for key in ("temperature", "motion", "open"):
            if key in data:
                value[key] = data[key]
        print(f"[{DEVICE_ID}] valeur forcée : {data}")
    except Exception as e:
        # message invalide : on l'ignore sans planter
        print(f"[{DEVICE_ID}] message invalide ignoré : {e}")


def next_measure():
    # calcule la prochaine mesure selon le type de capteur
    if SENSOR_TYPE == "temperature":
        # petite variation aléatoire autour de la valeur précédente
        value["temperature"] = round(value["temperature"] + random.uniform(-0.3, 0.3), 1)
        return {"temperature": value["temperature"]}
    if SENSOR_TYPE == "motion":
        if random.random() < 0.1:   # 10 % de chance de changer d'état
            value["motion"] = not value["motion"]
        return {"motion": value["motion"]}
    if SENSOR_TYPE == "door":
        if random.random() < 0.05:  # 5 % de chance de changer d'état
            value["open"] = not value["open"]
        return {"open": value["open"]}
    raise ValueError(f"SENSOR_TYPE inconnu : {SENSOR_TYPE}")


# connexion au broker, puis écoute en arrière-plan
client = make_client(f"{DEVICE_ID}-sensor", on_connect, on_message)
client.loop_start()

# boucle principale : une mesure toutes les PERIOD secondes
while True:
    payload = {"device_id": DEVICE_ID, "ts": now(), **next_measure()}
    publish_json(client, TELEMETRY_TOPIC, payload)
    time.sleep(PERIOD)