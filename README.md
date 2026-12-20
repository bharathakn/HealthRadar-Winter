# HealthRadar Winter — AI-Powered Seasonal Health Intelligence

**AWS Winter Hacks 2026 · Team 404 THINKERS · Bengaluru**

HealthRadar Winter is a Streamlit prototype for reviewing respiratory illness reports alongside air quality, weather and local hospital listings. It uses a winter planning scenario with historical sample data. The dashboard works without the optional local AI model.

## Winter problem and solution

A team preparing for winter needs to know which localities have reported respiratory illness, what environmental observations are available and which hospitals are listed nearby. Separate files make it easy to overlook a gap between the observation dates.

Choose **KR Puram → Respiratory Infection → Analyze Outbreak**. The sample reports show 26 cases in April 2026. The first matching AQI observation is 140 on May 2. Seeing those dates together reveals a gap worth investigating before drawing conclusions about air quality and illness.

## Features and innovation

- Compare KR Puram and Whitefield using respiratory infection, viral fever or dengue reports.
- Review reported cases, severe cases, admissions, humidity, rainfall, weather conditions and AQI.
- Explore an illustrative Bengaluru map and a filtered hospital directory.
- Ask local Phi-3 for winter planning questions and data checks. If Ollama is unavailable, the rest of the dashboard still works.

The design separates shared environmental data from local clinical files. A team can replace either environmental CSV in S3 without distributing a new app build. The local model receives an aggregate summary, and the dashboard exposes the dates behind the comparison.

## Screenshots

Captured from the running Streamlit application with live S3 reads and Ollama offline.

| Respiratory review | Map and hospital directory |
| --- | --- |
| [![KR Puram sample case totals and dated air quality and weather observations](assets/winter-summary.png)](assets/winter-summary.png) | [![Bengaluru map and three listed hospitals in KR Puram](assets/winter-map.png)](assets/winter-map.png) |

## Data sources and interpretation

| Input | Source | Meaning |
| --- | --- | --- |
| Clinical reports | Local `data/raw/clinical_reports.csv` | April 25–26, 2026 demo reports. Totals sum all matching rows. |
| Hospitals | Local `data/raw/hospital_master.csv` | Static sample names and types. Beds and capacity are unknown. |
| Weather | S3 `weather_data.csv` | May 2–6, 2026 sample file at verification. First matching row per locality. |
| Air quality | S3 `aqi_data.csv` | May 2–6, 2026 sample file at verification. First matching row per locality. |
| Map | Folium and OpenStreetMap tiles | Simulated risk labels for KR Puram, Whitefield and Indiranagar are fixed in code. |

Treat the supplied records as demonstration data. Their clinical and sensor provenance has not been independently verified. The S3 requests are live. The readings are historical examples outside winter. The app neither synchronizes dates nor selects the newest reading. Viral Fever maps to the broader `FEVER` code, Respiratory Infection to `RESPIRATORY`, and Dengue to `DENGUE`.

## AWS integration

Amazon S3 is the only AWS application service integrated here. On each analysis, [the data loader](backend/data_loader.py) creates a Boto3 S3 client in `ap-south-1` and calls `get_object` twice against `healthradar-bharath-winter`. Pandas reads each response stream in memory. The loader closes the streams and checks required columns.

The AWS identity needs `s3:GetObject` on these two objects.

- `arn:aws:s3:::healthradar-bharath-winter/weather_data.csv`
- `arn:aws:s3:::healthradar-bharath-winter/aqi_data.csv`

The app uses Boto3's default credential chain and makes no writes. Failed authentication, denied access, missing objects or invalid environmental inputs produce a dashboard error. Local weather and AQI copies are examples only. No automatic fallback or sensor ingestion runs.

## Architecture

```mermaid
flowchart LR
    Local["Local clinical and hospital CSVs"] --> Data["Python and pandas"]
    S3["Amazon S3 · weather and AQI"] -->|Boto3 GetObject| Data
    Data --> Summary["Locality and illness summary"]
    Summary --> UI["Streamlit dashboard"]
    Summary --> AI["Optional local Ollama · phi3"]
    AI -->|Draft notes| UI
    Map["Folium · static example markers"] --> UI
    Local -->|Hospital directory| UI
```

See [architecture.md](architecture.md) for execution order, session state and failure handling.

## Tech stack and setup

Python 3.11+ recommended, Streamlit, pandas, Boto3 with CRT support, Folium, streamlit-folium and the Ollama Python client. Run from the repository root.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Use an authorized AWS profile or a role available to Boto3. For an existing named profile, run `export AWS_PROFILE=your-profile`. If using AWS CLI login sessions, run `aws login` before launch. No application `.env` file or Gemini key is required.

Without access to the team bucket, use your own private bucket in the same region, place the two sample files from `data/raw/` at its root and change `BUCKET` in `backend/data_loader.py`. Keep the two local clinical and hospital files in place.

```bash
python -m streamlit run app.py
```

Open [localhost:8501](http://localhost:8501). For optional AI notes, install [Ollama](https://ollama.com/download), start `ollama serve` if needed, then run `ollama pull phi3` in another terminal. Click **Analyze Outbreak** again.

### Verification

Run the offline tests with simulated AWS and Ollama responses, then separately check real S3 access with an authorized profile.

```bash
python -m unittest discover -s tests -v
python -c 'from backend.data_loader import load_all_data; _, _, w, a = load_all_data(); print(len(w), "weather rows,", len(a), "AQI rows")'
```

### Credential safety

An earlier commit tracked a populated `GEMINI_API_KEY` in `.env`. Treat it as exposed and revoke or rotate it. Untracking protects future snapshots only. The value remains in earlier history. Keep credentials and private health records out of this repository.

## Limitations, impact and future scope

This prototype supports discussion and data-quality checks. It has no validated disease prediction, causal analysis, diagnostic capability, live capacity monitoring or automated alerts. AI drafts require human review. No reduction in illness or response time has been measured.

The immediate benefit is a single review screen that makes mismatched dates visible. Future work includes collecting verified winter data, aligning observations by date, checking reporting coverage and evaluating any proposed risk model against held-out outcomes before use.

## Team, provenance and AI tools

**404 THINKERS** · Bharatha K N, Bhargav S Acharya, Vibha D Naik and B S Keerthikumari. These names come from the original README and [HealthRadar presentation](pdf/HEALTHRADAR.pdf).

- **Original HealthRadar** supplied the Streamlit interface, sample CSVs, outbreak summaries, hospital directory, map and Ollama code. The supplied `HealthRadar-main.zip` carries archive identifier `bdbdb4b821fd601dc1d9017b2fe04e7e48af67c6`. Its loader read all four CSVs locally. The archive is the baseline for this adaptation.
- **Winter repository history** begins with `d9b3f8a` on December 20, 2026, already containing the S3 adaptation and tests. Commit `351330b` on the same date includes dashboard resilience and clinical matching changes. These dates describe this repository's commits. They do not establish when the original project began.
- **Winter finalization** adds seasonal framing, dated environmental snapshots, explicit sample labels, a revised planning prompt, screenshots, documentation and credential hygiene. It retains the original interface and sample records.
- **AI disclosure** OpenAI Codex assisted with integration, debugging, tests and documentation. Ollama runs Phi-3 locally when available. The earlier presentation mentions Antigravity and Gemini. Gemini is absent from the current runtime.
