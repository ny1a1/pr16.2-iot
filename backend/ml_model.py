import sqlite3
import numpy as np
from sklearn.linear_model import LinearRegression

def load_data():
    conn = sqlite3.connect("data.db")
    c = conn.cursor()
    c.execute("SELECT soil_moisture, temperature, humidity, light_intensity, co2 FROM telemetry")
    rows = c.fetchall()
    conn.close()
    return rows

def train_model(rows):
    X = np.array([row for row in rows])
    y = np.array([0.3*row[0] + 0.2*row[1] + 0.2*row[2] + 0.1*row[3] + 0.2*row[4] for row in rows])
    
    model = LinearRegression()
    model.fit(X, y)
    return model

def predict_yield(model, new_data):
    prediction = model.predict([new_data])
    return prediction[0]

if __name__ == "__main__":
    rows = load_data()
    if len(rows) > 10:
        model = train_model(rows)
        test_data = [40, 25, 60, 500, 800]
        print("Predicted yield:", predict_yield(model, test_data))
    else:
        print("Not enough data to train the model.")