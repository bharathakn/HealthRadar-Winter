from io import BytesIO
from pathlib import Path
from unittest import TestCase
from unittest.mock import call, patch

from botocore.exceptions import (
    ClientError,
    EndpointConnectionError,
    LoginRefreshRequired,
    NoCredentialsError,
)
from streamlit.testing.v1 import AppTest

from backend.data_loader import EnvironmentalDataError, load_all_data, prepare_outbreak_summary


def csv_response(text):
    return {"Body": BytesIO(text.encode())}


WEATHER = "locality,humidity,rainfall,weather_condition\nKR Puram,61%,Light,Cloudy\n"


@patch("backend.data_loader.boto3.client")
class DataLoaderTests(TestCase):
    def test_summary_uses_s3(self, client):
        weather = csv_response(WEATHER)
        aqi = csv_response("locality,AQI\nKR Puram,42\n")
        get_object = client.return_value.get_object
        get_object.side_effect = [weather, aqi]
        summary = prepare_outbreak_summary("KR Puram", "Dengue")
        client.assert_called_once_with("s3", region_name="ap-south-1")
        self.assertEqual(get_object.call_args_list, [
            call(Bucket="healthradar-bharath-winter", Key="weather_data.csv"),
            call(Bucket="healthradar-bharath-winter", Key="aqi_data.csv"),
        ])
        self.assertEqual(summary["humidity"], "61%")
        self.assertEqual(summary["AQI"], 42)
        self.assertGreater(summary["total_hospitals"], 0)
        self.assertTrue(weather["Body"].closed and aqi["Body"].closed)

    def test_missing_credentials(self, client):
        client.side_effect = NoCredentialsError()
        with self.assertRaisesRegex(EnvironmentalDataError, "credentials"):
            load_all_data()

    def test_expired_login_uses_local_environmental_data(self, client):
        client.side_effect = LoginRefreshRequired()
        hospital, clinical, weather, aqi = load_all_data()
        self.assertGreater(len(hospital), 0)
        self.assertGreater(len(clinical), 0)
        self.assertGreater(len(weather), 0)
        self.assertGreater(len(aqi), 0)

    def test_aws_errors(self, client):
        for error, message in [
            (ClientError({"Error": {"Code": "NoSuchKey"}}, "GetObject"), "aqi_data.csv"),
            (EndpointConnectionError(endpoint_url="https://example.invalid"), "network"),
        ]:
            with self.subTest(error=error):
                client.return_value.get_object.side_effect = [csv_response(WEATHER), error]
                with self.assertRaisesRegex(EnvironmentalDataError, message):
                    load_all_data()

    def test_bad_aqi_data(self, client):
        for data in ["", "locality\nKR Puram", "locality,AQI\nWhitefield,42",
                     "locality,AQI\nKR Puram,invalid"]:
            with self.subTest(data=data):
                client.return_value.get_object.side_effect = [
                    csv_response(WEATHER), csv_response(data)
                ]
                with self.assertRaises(EnvironmentalDataError):
                    prepare_outbreak_summary("KR Puram", "Dengue")

    def test_dashboard_can_retry_after_access_denied(self, client):
        client.return_value.get_object.side_effect = [
            ClientError({"Error": {"Code": "AccessDenied", "Message": "private detail"}}, "GetObject"),
            csv_response(WEATHER), csv_response("locality,AQI\nKR Puram,42\n"),
        ]
        with patch("backend.llm_engine.get_ai_recommendation", return_value="Test") as ai:
            app = AppTest.from_file(str(Path("app.py").resolve()), default_timeout=15).run()
            app.sidebar.button[0].click().run()
            self.assertFalse(app.exception)
            self.assertIn("permissions", app.error[0].value)
            self.assertNotIn("private detail", app.error[0].value)
            ai.assert_not_called()
            app.sidebar.button[0].click().run()
            self.assertFalse(app.exception)
            self.assertFalse(app.error)
            self.assertEqual(app.metric[0].value, "KR Puram")
            ai.assert_called_once()

    def test_dashboard_survives_ollama_outage_and_rerun(self, client):
        client.return_value.get_object.side_effect = [
            csv_response(WEATHER), csv_response("locality,AQI\nKR Puram,42\n")
        ]
        with patch("backend.llm_engine.get_ai_recommendation", side_effect=ConnectionError) as ai:
            app = AppTest.from_file(str(Path("app.py").resolve()), default_timeout=15).run()
            app.sidebar.button[0].click().run()
            self.assertFalse(app.exception)
            self.assertIn("Ollama", app.warning[0].value)
            self.assertEqual(app.metric[2].value, "14")
            self.assertTrue(app.dataframe)
            app.run()
            self.assertEqual(app.metric[2].value, "14")
            ai.assert_called_once()
            app.sidebar.selectbox[1].select("Viral Fever").run()
            self.assertFalse(app.metric)

    def test_clinical_codes_match_dropdown_labels(self, client):
        for label, expected in [("Dengue", 14), ("Viral Fever", 47), ("Respiratory Infection", 26)]:
            with self.subTest(label=label):
                client.return_value.get_object.side_effect = [
                    csv_response(WEATHER), csv_response("locality,AQI\nKR Puram,42\n")
                ]
                summary = prepare_outbreak_summary("KR Puram", label)
                self.assertEqual(summary["new_cases"], expected)
