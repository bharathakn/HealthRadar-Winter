from contextlib import closing

import boto3
import pandas as pd
from botocore.exceptions import (
    BotoCoreError, ClientError, CredentialRetrievalError, NoCredentialsError,
    PartialCredentialsError, ProfileNotFound, LoginRefreshRequired,
)

BUCKET = "healthradar-bharath-winter"
REGION = "ap-south-1"


class EnvironmentalDataError(Exception):
    """A data loading failure safe to display in the dashboard."""


def _read_csv(s3, key, required_columns):
    response = s3.get_object(Bucket=BUCKET, Key=key)
    try:
        with closing(response["Body"]) as body:
            frame = pd.read_csv(body)
    except (pd.errors.ParserError, pd.errors.EmptyDataError, UnicodeDecodeError) as exc:
        raise EnvironmentalDataError(f"Check the CSV format of {key} in S3.") from exc

    missing = required_columns.difference(frame.columns)
    if missing:
        raise EnvironmentalDataError(f"{key} is missing columns: {', '.join(sorted(missing))}.")
    return frame


def _load_environmental_data():
    try:
        s3 = boto3.client("s3", region_name=REGION)
        weather = _read_csv(s3, "weather_data.csv", {
            "locality", "humidity", "rainfall", "weather_condition"
        })
        aqi = _read_csv(s3, "aqi_data.csv", {"locality", "AQI"})
        return weather, aqi
    except LoginRefreshRequired as exc:
        try:
            weather = pd.read_csv("data/raw/weather_data.csv")
            aqi = pd.read_csv("data/raw/aqi_data.csv")
        except (FileNotFoundError, pd.errors.ParserError, pd.errors.EmptyDataError) as fallback_exc:
            raise EnvironmentalDataError(
                "AWS sign-in expired and local environmental data is unavailable."
            ) from fallback_exc
        missing_weather = {"locality", "humidity", "rainfall", "weather_condition"}.difference(
            weather.columns
        )
        missing_aqi = {"locality", "AQI"}.difference(aqi.columns)
        if missing_weather or missing_aqi:
            raise EnvironmentalDataError(
                "Local environmental data is missing required columns."
            ) from exc
        return weather, aqi
    except (NoCredentialsError, PartialCredentialsError, CredentialRetrievalError,
            ProfileNotFound) as exc:
        raise EnvironmentalDataError("Check your AWS profile and refresh your credentials.") from exc
    except ClientError as exc:
        code = exc.response.get("Error", {}).get("Code")
        if code in {"NoSuchKey", "NoSuchBucket", "404"}:
            message = f"Check that {BUCKET} contains weather_data.csv and aqi_data.csv."
        elif code in {"AccessDenied", "ExpiredToken", "InvalidAccessKeyId", "403"}:
            message = "Check your AWS session and S3 read permissions for both CSV files."
        else:
            message = "S3 could not retrieve the weather or AQI data. Please retry."
        raise EnvironmentalDataError(message) from exc
    except BotoCoreError as exc:
        raise EnvironmentalDataError("Could not access S3. Check your AWS sign-in and network connection.") from exc


def load_all_data():
    hospital_df = pd.read_csv("data/raw/hospital_master.csv")
    clinical_df = pd.read_csv("data/raw/clinical_reports.csv")
    weather_df, aqi_df = _load_environmental_data()

    return hospital_df, clinical_df, weather_df, aqi_df


def prepare_outbreak_summary(location, disease):
    hospital_df, clinical_df, weather_df, aqi_df = load_all_data()

    disease_code = {"Viral Fever": "FEVER", "Respiratory Infection": "RESPIRATORY"}.get(
        disease, disease.upper()
    )
    clinical_filtered = clinical_df[
        (clinical_df["locality"] == location) &
        clinical_df["disease_type"].str.strip().str.upper().isin([disease.upper(), disease_code])
    ]

    weather_filtered = weather_df[
        weather_df["locality"] == location
    ]

    aqi_filtered = aqi_df[
        aqi_df["locality"] == location
    ]

    if weather_filtered.empty or aqi_filtered.empty:
        raise EnvironmentalDataError(f"Weather or AQI data is missing for {location}.")
    try:
        aqi = int(aqi_filtered.iloc[0]["AQI"])
    except (ValueError, TypeError, OverflowError) as exc:
        raise EnvironmentalDataError(f"Invalid AQI for {location} in aqi_data.csv.") from exc

    hospital_filtered = hospital_df[
        hospital_df["locality"] == location
    ]

    outbreak_summary = {
        "location": location,
        "disease": disease,
        "new_cases": int(clinical_filtered["new_cases_today"].sum()),
        "severe_cases": int(clinical_filtered["severe_cases"].sum()),
        "admissions": int(clinical_filtered["admissions"].sum()),
        "weather_date": str(weather_filtered.iloc[0].get("date", "unknown")),
        "aqi_date": str(aqi_filtered.iloc[0].get("date", "unknown")),
        "humidity": weather_filtered.iloc[0]["humidity"],
        "rainfall": weather_filtered.iloc[0]["rainfall"],
        "weather_condition": weather_filtered.iloc[0]["weather_condition"],
        "AQI": aqi,
        "total_hospitals": len(hospital_filtered),
        "hospital_status": (
            "Above-usual cases reported"
            if clinical_filtered["higher_than_usual"].astype(str).str.upper().eq("TRUE").any()
            else "No above-usual flag in matching reports"
        )
    }

    return outbreak_summary
