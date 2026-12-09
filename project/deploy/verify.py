"""Run from project/deploy with the course environment."""
import os
import secrets
import subprocess
import sys
import tempfile
from pathlib import Path

import pandas as pd
from fastapi.testclient import TestClient
from api import app
import serving

expected = pd.read_csv("expected_answers.csv")
with tempfile.TemporaryDirectory() as folder:
    output = Path(folder) / "answers.csv"
    subprocess.run([sys.executable, "serving.py", "sample_requests.csv", output], check=True)
    pd.testing.assert_frame_equal(pd.read_csv(output), expected)

client = TestClient(app)
key = secrets.token_urlsafe(32)
os.environ["PROJECT_API_KEY"] = key
headers = {"X-API-Key": key}
rows = expected[list(serving.REQUEST)].to_dict("records")
response = client.post("/predict/batch", json=rows, headers=headers)
assert response.status_code == 200
pd.testing.assert_frame_equal(pd.DataFrame(response.json()), expected)

trips = pd.read_csv("../data/bicimad_trips.csv")
times = pd.to_datetime(trips.unlock_date)
observed = pd.DataFrame({"unlock_hour": times.dt.hour, "unlock_minute": times.dt.minute}).drop_duplicates()
positive = observed.loc[serving.MODEL.predict_proba(observed)[:, 1] >= serving.CARD["threshold"]].iloc[0].to_dict()
assert client.post("/predict", json=positive, headers=headers).json()["long_trip_alert"]
row = rows[0]
assert client.post("/predict", json=row).status_code == 401
for bad in [dict(row, unlock_hour=24), dict(row, unlock_minute=60), {"unlock_hour": 7}, dict(row, bike=1)]:
    assert client.post("/predict", json=bad, headers=headers).status_code == 422
print("Batch, API, positive alert and five refusal cases passed.")
