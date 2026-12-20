import json
import time
from collections import defaultdict, deque
from common import make_client, publish_json, now

WINDOW = 3                        # moyenne sur 3 mesures
TEMP_MIN, TEMP_MAX = -10.0, 50.0  # températures acceptées
HEARTBEAT = 60                    # on renvoie l'état toutes les 60 s

temps = defaultdict(lambda: deque(maxlen=WINDOW))  # dernières températures
last_sent = {}                    # dernière valeur envoyée par capteur


def reject(client, topic, raw, reason):
    # on signale le message refusé sans arrêter le programme
    print(f"[gateway] rejeté ({topic}) : {reason}")
    publish_json(client, "home/gateway/rejected", {
        "ts": now(), "topic": topic, "reason": reason, "payload": raw[:200]})


def on_connect(client, userdata, flags, reason_code, properties):
    print(f"[gateway] connectée au broker ({reason_code})")
    client.subscribe("home/+/raw")   # on écoute les mesures brutes


def on_message(client, userdata, msg):
    raw = msg.payload.decode("utf-8", errors="replace")
    try:
        # 1. Validation : le message doit être du JSON avec device_id et ts
        data = json.loads(raw)
        if not isinstance(data, dict):
            raise ValueError("le message n'est pas un objet JSON")
        device_id = data["device_id"]
        ts = data["ts"]
    except (json.JSONDecodeError, KeyError, ValueError) as e:
        reject(client, msg.topic, raw, f"message invalide : {e!r}")
        return

    try:
        if "temperature" in data:
            t = data["temperature"]
            # la température doit être un nombre
            if isinstance(t, bool) or not isinstance(t, (int, float)):
                reject(client, msg.topic, raw, "température non numérique")
                return
            # 2. Filtrage : on refuse les valeurs aberrantes
            if not TEMP_MIN <= t <= TEMP_MAX:
                reject(client, msg.topic, raw, f"température aberrante : {t}")
                return
            # 3. Agrégation : moyenne des dernières mesures
            temps[device_id].append(t)
            avg = round(sum(temps[device_id]) / len(temps[device_id]), 1)
            out = {"device_id": device_id, "ts": ts,
                   "temperature": avg, "temperature_raw": t}

        elif "motion" in data or "open" in data:
            key = "motion" if "motion" in data else "open"
            value = data[key]
            # ces capteurs envoient seulement vrai ou faux
            if not isinstance(value, bool):
                reject(client, msg.topic, raw, f"{key} doit être vrai ou faux")
                return
            # on envoie seulement quand l'état change
            previous = last_sent.get(device_id)
            changed = previous is None or previous[0] != value
            expired = previous is not None and time.time() - previous[1] > HEARTBEAT
            if not (changed or expired):
                return
            last_sent[device_id] = (value, time.time())
            out = {"device_id": device_id, "ts": ts, key: value}

        else:
            reject(client, msg.topic, raw, "aucune grandeur reconnue")
            return

        # 4. Transmission : on publie le message propre
        publish_json(client, f"home/{device_id}/telemetry", out)
        print(f"[gateway] transmis : {out}")

    except Exception as e:
        # erreur inattendue : la passerelle ne s'arrête pas
        reject(client, msg.topic, raw, f"erreur de traitement : {e!r}")


# connexion au broker puis écoute
client = make_client("gateway", on_connect, on_message)
client.loop_forever()