# BiciMAD long-trip alert | Deployment report

## 0. Summary

The EMT operations supervisor can screen recent unlocks for journeys likely to exceed 30 minutes. A batch produces a review list at shift handover. The API scores new unlocks between handovers. At the illustrative pilot volume, the estimated monthly compute charge is USD 0 with an available free allowance. The model caught four of 97 long trips on the historical holdout. Live dock information remains essential before moving bikes.

## 1. Who uses it, when, and through which route

At handover an analyst can take a CSV of recent departures from the operations system and add a score to each row. Between runs an internal operations console could submit one new unlock as it arrives. Batch suits a supervisor reviewing several departures together and leaves a comparable record of each run. The API suits an existing console because the operator can keep the live occupancy view open. The internal web app provides a form for supervisors without an integrated console. It calls the authenticated API and uses the same decision threshold.

## 2. The serving contract

Each row describes one actual unlock. The caller extracts the hour and minute from the local Madrid station clock. Both values are integers, in the ranges 0–23 and 0–59 respectively. No station history lookup is needed. The service receives neither the date of return nor elapsed trip time. Both would be unavailable at the decision moment. An incident in which upstream timestamps start arriving in UTC could produce valid but misleading requests. Confirm the local-time conversion when connecting a new source.

An example request is `{"unlock_hour":13,"unlock_minute":38}`. The example in the checked-in sample returns a probability of 0.085 and a false long-trip alert. The threshold in the card applies before rounding. Keep the original row order when joining batch answers back to the operator's display. Different trips can legitimately have identical clock readings.

## 3. Files and how to run them

From the repository root, activate the course Python environment. Use the scikit-learn version recorded in the card for the saved estimator. To rebuild with another compatible course environment, execute the evaluation notebook from the project directory first. The model lives one directory above the service. The card supplies its threshold, input order and training versions. The API imports the same prediction function as the CSV command.

```powershell
cd project/deploy
python serving.py sample_requests.csv answers.csv
$env:PROJECT_API_KEY = python -c "import secrets; print(secrets.token_urlsafe(32))"
python -m uvicorn api:app --host 127.0.0.1 --port 8000
```

For the operator app open http://127.0.0.1:8000/, enter a Madrid unlock time and the operations key, then select **Check trip**. The app.html page is served by the same process.

Open the local interactive documentation at http://127.0.0.1:8000/docs. For scripted requests supply the generated value in the X-API-Key header. Use POST /predict for one row or POST /predict/batch for up to 500. GET /health lets an operator confirm that the process is running. Stop the local server with Ctrl+C.

## 4. Proof that it works

The notebook reloads the serialized model and records its answers in expected_answers.csv. The twelve inputs come from the training extract. Running verify.py from this folder exercises the CSV command and the FastAPI application against those answers, including the displayed probabilities. It also checks a positive decision from an observed unlock, so a service that always returns false cannot pass. The rejection cases cover missing credentials (401), an hour of 24, a minute of 60, a missing minute and an unexpected field (all 422). The verification uses a temporary key and temporary output file. A browser check submitted 13:38 through the app and confirmed the expected 8.5% score.

![Operator app returning the verified probability](app.png)

## 5. Security and data protection

|Risk|Control and owner|
|---|---|
|Unauthorized scoring|The API checks a secret on prediction routes. Operations should restrict network access and rotate the key.|
|Oversized requests|The API caps batch length at 500. A production gateway should add rate and body-size limits.|
|Tampered model|Load only the reviewed repository artifact. Release staff should verify its checksum before rollout.|
|Exposure of movement patterns|Only two clock fields enter the model. Restrict access to source trips and avoid logging payloads.|
|Operational outage|Keep the occupancy console available and fall back to manual review.|

Bike identifiers and location histories can become identifying when linked with other records. For a real pilot, EMT should review the processing purpose, lawful basis and retention period with its privacy officer under the GDPR. Keep operational data and backups in an approved EU region. Restrict access by role and record deployment version, latency, request count and error status. Do not retain raw route histories in API logs. The public sample contains only times of day.

## 6. Cloud and cost

For a 30-day pilot assume one two-minute batch daily and 100 single-second API calls per day. At one vCPU and two GiB, the total is 6,600 vCPU-seconds and 13,200 GiB-seconds. In West Europe, Azure Container Apps Jobs and an Azure Container App on Consumption can scale to zero. The published monthly grants of 180,000 vCPU-seconds, 360,000 GiB-seconds and two million requests cover this workload. Estimated compute is USD 0 assuming those subscription allowances are available. Google Cloud Run Jobs and a Cloud Run service in Belgium also fit within published free usage at this scale. For Azure the calculator represents the 3,600 batch seconds and 3,000 interactive seconds as 6,600 equivalent single-second executions at concurrency one. This conservatively counts batch seconds as requests too. The web page shares the API container. Google is estimated using its public pricing table. Registry, logs, network traffic, startup time and shared-account consumption can change the bill. With tuned thresholds the forest needs 83 extra reviews per 1,489 trips over the tree and catches 14 extra long journeys. Their value must cover the extra checking time and maintenance of live historical features.

The [Azure Pricing Calculator](https://azure.microsoft.com/en-us/pricing/calculator/?service=container-apps) returned USD 0.00 per month with West Europe, Consumption, 0.0066 million equivalent requests, concurrency one, 1,000 ms per execution, one vCPU and two GiB. See the [calculator capture](azure-estimate.png).

## 7. The architecture, updated

```mermaid
flowchart LR
 A[Historical trip CSV] --> B[Cleaning and model evaluation]
 B --> C[Saved tree and model card]
 C --> D[Shared prediction function]
 E[Batch CSV] --> D
 J[Operator web app] --> F[Authenticated API]
 F --> D
 D --> G[Probability and alert]
 G -. planned .-> H[Operations console with live dock availability]
 H -. planned .-> I[Supervisor dispatch decision]
```

## 8. Limits and what the stakeholder should know

The tree's 28 test warnings included 24 false alarms. It missed 93 extended trips. Check observed station availability before acting and continue normal fleet review when no alert appears. During downtime use the existing occupancy workflow. For a shadow trial, record precision, missed journeys by hour and station, and operator time spent reviewing alerts. Evaluate on later dates including weekends and changes in weather before authorizing dispatch use.

## 9. References

- Ayuntamiento de Madrid. (2023). *BiciMAD trip records* [Data set]. https://datos.madrid.es/
- Moises-dsci. (2026). *Lesson 10: Model deployment* [Course materials]. https://github.com/Moises-dsci/BPS-Dsci
- Microsoft. (n.d.). *Azure Container Apps pricing*. https://azure.microsoft.com/en-us/pricing/details/container-apps/
- Google Cloud. (n.d.). *Cloud Run pricing*. https://cloud.google.com/run/pricing
- European Parliament & Council. (2016). *Regulation (EU) 2016/679*. https://eur-lex.europa.eu/eli/reg/2016/679/oj

