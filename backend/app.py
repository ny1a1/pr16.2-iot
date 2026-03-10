from flask import Flask, request, jsonify
from flask_cors import CORS
from flask_jwt_extended import JWTManager, create_access_token, jwt_required, get_jwt
import sqlite3, os, json
import paho.mqtt.client as mqtt
from ml_model import load_data, train_model, predict_yield

app = Flask(__name__)
app.config["JWT_SECRET_KEY"] = os.getenv("JWT_SECRET_KEY", 'default-very-super-secret-key1234567890')
jwt = JWTManager(app)
CORS(app)

def init_db():
    conn = sqlite3.connect("data.db")
    c = conn.cursor()
    c.execute("""CREATE TABLE IF NOT EXISTS telemetry (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        soil_moisture REAL,
        temperature REAL,
        humidity REAL,
        light_intensity REAL,
        co2 REAL,
        timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
    )""")
    conn.commit()
    conn.close()

def on_message(client, userdata, msg):
    data = json.loads(msg.payload.decode())
    conn = sqlite3.connect("data.db")
    c = conn.cursor()
    c.execute("INSERT INTO telemetry (soil_moisture, temperature, humidity, light_intensity, co2) VALUES (?,?,?,?,?)",
              (data["soil_moisture"], data["temperature"], data["humidity"], data["light_intensity"], data["co2"]))
    conn.commit()
    conn.close()
    print("Saved telemetry:", data)

@app.route("/login", methods=["POST"])
def login():
    username = request.json.get("username")
    password = request.json.get("password")

    if username == "admin" and password == "admin":
        token = create_access_token(identity=username, additional_claims={"role": "admin"})
        return jsonify(access_token=token)
    elif username == "farmer" and password == "farmer":
        token = create_access_token(identity=username, additional_claims={"role": "farmer"})
        return jsonify(access_token=token)
    elif username == "agronomist" and password == "agronomist":
        token = create_access_token(identity=username, additional_claims={"role": "agronomist"})
        return jsonify(access_token=token)
    else:
        return jsonify({"error": "Bad credentials"}), 401

@app.route("/telemetry", methods=["POST"])
@jwt_required()
def telemetry():
    data = request.json
    conn = sqlite3.connect("data.db")
    c = conn.cursor()
    c.execute("INSERT INTO telemetry (soil_moisture, temperature, humidity, light_intensity, co2) VALUES (?,?,?,?,?)",
          (data["soil_moisture"], data["temperature"], data["humidity"], data["light_intensity"], data["co2"]))
    conn.commit()
    conn.close()
    irrigation = "ON" if data["soil_moisture"] < 30 else "OFF"
    ventilation = "ON" if data["co2"] > 1000 else "OFF"
    grow_lights = "ON" if data["light_intensity"] < 300 else "OFF"
    return jsonify({"status": "ok", "irrigation": irrigation, "ventilation": ventilation, "grow_lights": grow_lights})

@app.route("/telemetry", methods=["GET"])
def get_data():
    conn = sqlite3.connect("data.db")
    c = conn.cursor()
    c.execute("SELECT * FROM telemetry ORDER BY timestamp DESC LIMIT 10")
    rows = c.fetchall()
    conn.close()
    return jsonify(rows)

@app.route("/predict", methods=["GET"])
def predict():
    rows = load_data()
    if len(rows) > 10:
        model = train_model(rows)
        last = rows[-1]
        prediction = predict_yield(model, last)
        return jsonify({"predicted_yield": prediction})
    else:
        return jsonify({"error": "Not enough data"})

@app.route("/analytics", methods=["GET"])
@jwt_required()
def analytics():
    claims = get_jwt()
    if claims.get("role") not in ["farmer", "agronomist", "admin"]:
        return jsonify({"error": "Access denied"}), 403

    conn = sqlite3.connect("data.db")
    c = conn.cursor()

    c.execute("""
        SELECT AVG(soil_moisture), AVG(temperature), AVG(humidity),
               AVG(light_intensity), AVG(co2)
        FROM telemetry
        WHERE timestamp >= datetime('now', '-1 day')
    """)
    day_avg = c.fetchone()

    c.execute("""
        SELECT AVG(soil_moisture), AVG(temperature), AVG(humidity),
               AVG(light_intensity), AVG(co2)
        FROM telemetry
        WHERE timestamp >= datetime('now', '-7 day')
    """)
    week_avg = c.fetchone()

    conn.close()

    return jsonify({
        "day_avg": {
            "soil_moisture": day_avg[0],
            "temperature": day_avg[1],
            "humidity": day_avg[2],
            "light_intensity": day_avg[3],
            "co2": day_avg[4]
        },
        "week_avg": {
            "soil_moisture": week_avg[0],
            "temperature": week_avg[1],
            "humidity": week_avg[2],
            "light_intensity": week_avg[3],
            "co2": week_avg[4]
        }
    })

@app.route("/actuators", methods=["POST"])
@jwt_required()
def actuators():
    claims = get_jwt()
    if claims.get("role") != "admin":
        return jsonify({"error": "Access denied"}), 403

    data = request.json
    global current_pump_state, current_fan_state, current_lights_state
    current_pump_state = data.get("pump", current_pump_state)
    current_fan_state = data.get("fan", current_fan_state)
    current_lights_state = data.get("lights", current_lights_state)

    mqtt_client.publish("actuators/pump", current_pump_state)
    mqtt_client.publish("actuators/fan", current_fan_state)
    mqtt_client.publish("actuators/lights", current_lights_state)

    return jsonify({
        "status": "ok",
        "pump": current_pump_state,
        "fan": current_fan_state,
        "lights": current_lights_state
    })

@app.route("/actuators", methods=["GET"])
@jwt_required()
def get_actuators():
    return jsonify({
        "pump": current_pump_state,
        "fan": current_fan_state,
        "lights": current_lights_state
    })

if __name__ == "__main__":
    current_pump_state = "OFF"
    current_fan_state = "OFF"
    current_lights_state = "OFF"
    init_db()

    mqtt_client = mqtt.Client()
    mqtt_client.on_message = on_message
    mqtt_client.connect("mqtt", 1883, 60)
    mqtt_client.subscribe("telemetry/sensors")
    mqtt_client.loop_start()

    app.run(host="0.0.0.0", port=5000)