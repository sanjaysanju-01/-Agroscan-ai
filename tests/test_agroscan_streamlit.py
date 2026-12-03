import unittest
from pathlib import Path

from streamlit.testing.v1 import AppTest

from agroguide import ask_agroguide, load_kaggle_disease_records
from agroscan_ml import analyze_uploaded_leaf, interpret_model_prediction, load_trained_detector
from soil_scanner import evaluate_soil_check
from voice_assistant import build_voice_widget_html, get_speech_locale


class AgroScanStreamlitTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model, cls.class_names = load_trained_detector()
        cls.root = Path(__file__).resolve().parent.parent

    def test_agroguide_uses_scan_context_and_supports_english_and_kannada(self):
        records = load_kaggle_disease_records()
        self.assertGreaterEqual(len(records), 30)

        no_scan = ask_agroguide(
            "What is wrong with my leaf?",
            scan_result=None,
            language="en",
            use_cloud_if_configured=False,
        )
        self.assertFalse(no_scan["used_scan_context"])
        self.assertIn("not scanned", no_scan["answer"].lower())

        sample_scan = {
            "is_clear_image": True,
            "plant_name": "Tomato",
            "possible_disease": "Early blight",
            "confidence": 78,
            "status_tone": "warning",
            "immediate_steps": ["Remove heavily damaged lower leaves."],
            "prevention_steps": ["Rotate nightshade crops next season."],
            "product_options": [{"category": "Copper-based fungicide"}],
            "safety_guidance": {
                "people": "Wear gloves.",
                "pollinators": "Avoid open flowers.",
                "edible_crops": "Follow pre-harvest wait times.",
            },
        }
        en_reply = ask_agroguide(
            "How should I treat this?",
            scan_result=sample_scan,
            language="en",
            use_cloud_if_configured=False,
        )
        self.assertTrue(en_reply["used_scan_context"])
        self.assertIn("Early blight", en_reply["answer"])

        kn_reply = ask_agroguide(
            "ಇದಕ್ಕೆ ಸುರಕ್ಷಿತ ಆರೈಕೆ ಏನು?",
            scan_result={
                **sample_scan,
                "plant_name": "ಟೊಮೇಟೊ (Tomato)",
                "possible_disease": "ಅರ್ಲಿ ಬ್ಲೈಟ್ (Early blight)",
            },
            language="kn",
            use_cloud_if_configured=False,
        )
        self.assertTrue(kn_reply["used_scan_context"])
        self.assertIn("ಅರ್ಲಿ ಬ್ಲೈಟ್", kn_reply["answer"])

    def test_trained_resnet34_model_runs_real_inference_without_fake_predictions(self):
        early_blight_path = self.root / "public" / "images" / "sample-early-blight.jpg"
        healthy_path = self.root / "public" / "images" / "sample-healthy-leaf.jpg"

        eb_result = analyze_uploaded_leaf(
            early_blight_path.read_bytes(),
            early_blight_path.name,
            self.model,
            self.class_names,
            language="en",
        )
        self.assertTrue(eb_result["is_clear_image"])
        self.assertEqual(eb_result["status_tone"], "warning")
        self.assertRegex(eb_result["possible_disease"], r"blight|spot|fungal/i|Early blight".replace("/i", ""))
        self.assertGreaterEqual(len(eb_result["prevention_steps"]), 1)

        healthy_result = analyze_uploaded_leaf(
            healthy_path.read_bytes(),
            healthy_path.name,
            self.model,
            self.class_names,
            language="en",
        )
        self.assertTrue(healthy_result["is_clear_image"])
        self.assertEqual(healthy_result["status_tone"], "healthy")

        unclear_result = interpret_model_prediction(
            {
                "predictions": [{"rawClass": "Tomato___healthy", "probability": 8.0}],
                "backgroundProbability": 92.0,
                "sharpness": 5.0,
                "qualityMetrics": {"foliageRatio": 0.02, "flatUiRatio": 0.85, "gridLineCount": 2},
                "lesionMetrics": {},
            },
            file_name="Screenshot_1.png",
            language="kn",
        )
        self.assertFalse(unclear_result["is_clear_image"])
        self.assertIsNone(unclear_result["confidence"])
        self.assertEqual(unclear_result["immediate_steps"], [])

    def test_voice_assistant_helpers_and_streamlit_app_pages_render_cleanly(self):
        self.assertEqual(get_speech_locale("kn"), "kn-IN")
        self.assertEqual(get_speech_locale("en"), "en-US")
        widget_html = build_voice_widget_html(language="kn", latest_answer="ಟೊಮೇಟೊ ಎಲೆಗೆ ಬುಡದಲ್ಲಿ ನೀರು ಹಾಕಿ.")
        self.assertIn("kn-IN", widget_html)
        self.assertIn("ಮೈಕ್ರೊಫೋನ್", widget_html)

        at = AppTest.from_file(str(self.root / "streamlit_app.py"), default_timeout=45)
        at.run()
        self.assertFalse(at.exception)

        # Navigate across AgroScan AI, Soil Scanner, AgroGuide AI, Kannada Voice, and Farmer Dashboard
        for key in ["top_nav_scan", "top_nav_soil", "top_nav_guide", "top_nav_voice", "top_nav_dashboard", "top_nav_home"]:
            at.button(key=key).click().run()
            self.assertFalse(at.exception, f"Page {key} raised an unexpected Streamlit exception")

    def test_soil_scanner_validation_and_no_fabricated_readings(self):
        bad = evaluate_soil_check({"ph": "12.5", "moisture": "-2"}, language="en")
        self.assertFalse(bad["valid"])
        self.assertIn("ph", bad["errors"])
        self.assertIn("moisture", bad["errors"])

        no_readings = evaluate_soil_check({"crop": "Tomato"}, language="en")
        self.assertTrue(no_readings["valid"])
        self.assertTrue(no_readings["report"]["needs_lab_notice"])
        self.assertEqual(no_readings["report"]["parameters"], [])
        self.assertIn("laboratory soil test", no_readings["report"]["summary"].lower())

        measured = evaluate_soil_check(
            {"ph": "6.5", "moisture": "32", "measurement_source": "sensor-measured", "crop": "Rice"},
            language="kn",
        )
        self.assertTrue(measured["valid"])
        self.assertFalse(measured["report"]["needs_lab_notice"])
        self.assertEqual(measured["report"]["parameters"][0]["source_tag"], "sensor-measured")


if __name__ == "__main__":
    unittest.main()
