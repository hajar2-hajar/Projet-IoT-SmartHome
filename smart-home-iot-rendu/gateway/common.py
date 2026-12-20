import os
import json
import time
from datetime import datetime, timezone
import paho.mqtt.client as mqtt

# adresse du broker : le nom du service Docker, pas localhost
HOST = os.getenv("MQTT_HOST", "mosquitto")


def now():
    # horodatage UTC au format ISO 8601
    return datetime.now(timezone.utc).isoformat()


def make_client(client_id, on_connect=None, on_message=None):
    # crée un client MQTT avec identifiant et mot de passe (lus dans le .env)
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=client_id)
    client.username_pw_set(os.environ["MQTT_USER"], os.environ["MQTT_PASS"])
    if on_connect:
        client.on_connect = on_connect
    if on_message:
        client.on_message = on_message
    # résilience : on réessaie tant que le broker n'est pas disponible
    while True:
        try:
            client.connect(HOST, 1883)
            break
        except Exception as e:
            print(f"Broker indisponible ({e}), nouvel essai dans 3 s")
            time.sleep(3)
    return client


def publish_json(client, topic, payload, retain=False):
    # publie un dictionnaire Python sous forme de message JSON
    client.publish(topic, json.dumps(payload), retain=retain)