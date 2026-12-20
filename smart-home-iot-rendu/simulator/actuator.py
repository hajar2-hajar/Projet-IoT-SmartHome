import os
import json
from common import make_client, publish_json, now

# l'équipement (lampe ou chauffage) est donné par docker-compose.yml
DEVICE_ID = os.getenv("DEVICE_ID", "light-salon")
CMD_TOPIC = f"home/{DEVICE_ID}/cmd"       # commandes reçues
STATE_TOPIC = f"home/{DEVICE_ID}/state"   # état renvoyé

# état interne de l'équipement
state = {"power": "OFF"}


def report_state(client):
    # publie l'état réel ; retain=True : le broker garde le dernier état connu
    publish_json(client, STATE_TOPIC,
                 {"device_id": DEVICE_ID, "ts": now(), **state}, retain=True)


def on_connect(client, userdata, flags, reason_code, properties):
    print(f"[{DEVICE_ID}] connecté au broker ({reason_code})")
    client.subscribe(CMD_TOPIC)   # on écoute les commandes
    report_state(client)          # on annonce l'état dès la connexion


def on_message(client, userdata, msg):
    # commande reçue : on la valide avant de l'exécuter
    try:
        data = json.loads(msg.payload)
        command = str(data["command"]).upper()
        if command not in ("ON", "OFF"):
            raise ValueError(f"commande inconnue : {command}")
    except Exception as e:
        # message invalide : on l'ignore sans planter
        print(f"[{DEVICE_ID}] message invalide ignoré : {e}")
        return
    state["power"] = command
    print(f"[{DEVICE_ID}] commande reçue -> {command}")
    report_state(client)  # l'état renvoyé est la source de vérité


# connexion au broker, puis écoute permanente
client = make_client(f"{DEVICE_ID}-actuator", on_connect, on_message)
client.loop_forever()