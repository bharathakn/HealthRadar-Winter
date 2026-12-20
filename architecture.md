# HealthRadar Winter — AI-Powered Seasonal Health Intelligence

## Runtime architecture

A single Streamlit process serves the dashboard. Amazon S3 stores the environmental CSVs. Ollama runs separately and is optional.

```mermaid
flowchart TD
    UI["app.py · Streamlit sidebar"] -->|Analyze Outbreak| Load["backend/data_loader.py"]
    Local["Local hospital and clinical CSVs"] --> Load
    Auth["Boto3 default credential chain"] --> Client["S3 client · ap-south-1"]
    Load -->|Two GetObject requests| Client
    Client --> Bucket["healthradar-bharath-winter"]
    Bucket -->|Weather and AQI response streams| Load
    Load -->|Summary| State["Streamlit session state"]
    Load -->|Environmental data error| Stop["Show error and stop this run"]
    State --> View["Metrics and seasonal summary"]
    State -->|New analysis only| AI["backend/llm_engine.py · Ollama phi3"]
    AI --> Notes["Planning notes or availability warning"]
    View --> Map["backend/map_generator.py · static Folium markers"]
    Local --> Directory["backend/hospital_dashboard.py · filter hospital list"]
```

## One analysis

1. The sidebar supplies a locality and illness. A click clears the previous summary, then reads `data/raw/hospital_master.csv` and `data/raw/clinical_reports.csv` relative to the working directory.
2. Boto3 creates an S3 client for `ap-south-1`. It retrieves `weather_data.csv` and `aqi_data.csv` by exact key from `healthradar-bharath-winter`. Pandas parses each response body in memory. The loader closes both streams. There is no bucket listing, write, local fallback or scheduled refresh.
3. The loader matches the locality and normalizes disease labels. It sums reported cases, severe cases and admissions across matching dates. The status reflects the reports' `higher_than_usual` field. A count of listed hospitals provides directory context.
4. Weather and AQI each use the first matching row in file order. The summary displays the two dates independently or `unknown` when the date column is absent. No date join, seasonal model or forecast runs.
5. Streamlit retains the summary and optional notes in session state. Results appear only for matching controls. Clicking again reads the files again. A map interaction does not request another analysis.
6. The Ollama client sends the aggregate summary to `phi3` with a 90-second client timeout. It receives no individual clinical rows. Folium renders three fixed example markers using external map tiles. The hospital panel rereads the local directory and displays matching names and types.

## Failures and boundaries

- AWS credential, permission, missing object and connection failures stop the analysis with a dashboard error. The loader also checks required environmental columns, locality coverage and AQI conversion.
- Ollama connection and request failures show a warning. The map and directory remain available. Missing local CSVs and incompatible local schemas can still stop a run.
- Only S3 is integrated as an AWS application service. The repository contains no automated ingestion, hosted inference, alert dispatch or AWS application deployment. Use sample data only.
