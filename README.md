# HealthRadar

"AI-Powered Disease Prevention & Outbreak Intelligence Platform"  
Predict Early → Prevent Faster → Act Smarter

## Team
- **Team Name**: 404 THINKERS
- **Members**:
  - Bharatha K N
  - Bhargav S Acharya
  - Vibha D Naik
  - B S Keerthikumari

## Problem Statement
Current Public Health Systems Are Reactive:
- People get sick → Hospitals overflow → Government reacts → Too late
- Issues: Delayed outbreak response, preventable deaths, poor resource allocation, blind vaccine deployment, high-risk communities suffer more

## Solution
HealthRadar provides a comprehensive AI-powered platform for proactive disease prevention and outbreak intelligence.

## Core Features

### 1. Outbreak Detection Engine
Predict outbreaks early using clinical, weather, and air quality data.

### 2. Vulnerability Heatmap
Explore a map with illustrative risk markers. These markers are static.

### 3. Clinical Monitoring Dashboard
Hospital reporting and validation system.

### 4. AI Recommendation Engine
Government action suggestions powered by local LLM.

## System Architecture
```
Local hospital and clinical CSVs + Amazon S3 weather and AQI CSVs
    ↓
Python Data Engine
    ↓
Local LLM (Ollama phi3)
    ↓
AI Recommendations
    ↓
Streamlit Dashboard
    ↓
Government Decision Support
```

## Technology Stack

### Frontend
- Streamlit
- Folium (maps)

### Backend
- Python
- Pandas (data processing)

### AI Layer
- Ollama (local LLM)
- Phi-3 model

### Data Sources
- Local CSV files for hospitals and clinical reports
- Amazon S3 via Boto3 for weather and air quality

## Prerequisites

### System Requirements
- Python 3.11+ recommended
- Ollama is optional for the dashboard and required for AI recommendations.

### Local Models Needed
- **Phi-3**: A 3.8B parameter language model by Microsoft, optimized for local inference.
  - Download and install via Ollama: `ollama pull phi3`

## Installation

1. **Clone the repository** (if applicable) or navigate to the project directory.

2. **Install Python dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Set up Ollama for AI recommendations (optional)**:
   - Download Ollama from [ollama.ai](https://ollama.ai)
   - Install it on your system
   - Pull the Phi-3 model:
     ```bash
     ollama pull phi3
     ```
   - If the local service is stopped, run `ollama serve` in a separate terminal before pulling the model. When Ollama is unavailable, the dashboard still displays metrics, the map and hospital data. Click **Analyze Outbreak** again after starting the service.

4. **Set up the data sources**

   Keep `hospital_master.csv` and `clinical_reports.csv` in `data/raw/`. Each time you click **Analyze Outbreak**, Boto3 reads two objects from the root of `healthradar-bharath-winter` in `ap-south-1`.

   | Object key | Required columns |
   | --- | --- |
   | `weather_data.csv` | `locality`, `humidity`, `rainfall`, `weather_condition` |
   | `aqi_data.csv` | `locality`, `AQI` |

   Include both KR Puram and Whitefield. The dashboard uses the first matching row in each file. Local copies of these two files are unused.

5. **Configure AWS access**

   Grant the application's AWS identity `s3:GetObject` on both objects.

   - `arn:aws:s3:::healthradar-bharath-winter/weather_data.csv`
   - `arn:aws:s3:::healthradar-bharath-winter/aqi_data.csv`

   Boto3 uses its default credential chain. For local development, sign in with `aws login` using the AWS CLI or select an existing profile with `export AWS_PROFILE=my-profile`. The Boto3 CRT dependency supports AWS CLI login sessions. On AWS, use an IAM role. Keep credentials out of source code and version control.

   If loading fails, the dashboard displays an error and skips the AI request. Check your AWS session, permissions, connection and object keys, then click **Analyze Outbreak** again.

## Test the integration

Run these commands from the project root. The automated tests simulate S3 and Ollama, including a dashboard retry after access is denied.

```bash
python -m unittest discover -s tests -v
```

To verify live S3 access without starting Ollama, run the following with your AWS profile active.

```bash
python -c 'from backend.data_loader import load_all_data; _, _, weather, aqi = load_all_data(); print(len(weather), "weather rows,", len(aqi), "AQI rows")'
```

## How to Run

1. **Start the Streamlit application**:
   ```bash
   streamlit run app.py
   ```

2. **Access the dashboard**:
   - Open your browser and go to `http://localhost:8501`
   - The EpiSense Dashboard will load with outbreak monitoring and AI recommendations

## Usage

- **Outbreak Dashboard**: View totals across matching report dates. Viral Fever uses the broader FEVER code and Respiratory Infection uses RESPIRATORY
- **Vulnerability Heatmap**: Interactive map showing high-risk areas
- **Clinical Monitoring**: Hospital status and patient data
- **AI Recommendations**: Get AI-powered suggestions for government actions

## Real-World Impact

HealthRadar helps governments:
- Prevent outbreaks early
- Reduce preventable deaths
- Optimize vaccines and resources
- Improve hospital readiness
- Protect vulnerable communities
- Transition from reactive to preventive healthcare

## Future Scope

- Real-time Google Trends integration
- Live AQI and weather APIs
- District-level government deployment
- Multilingual citizen alerts
- SMS outbreak warnings
- State-wide outbreak monitoring
- National disease intelligence platform
