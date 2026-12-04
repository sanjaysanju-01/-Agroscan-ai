import unittest
from pathlib import Path

from streamlit.testing.v1 import AppTest

from agroguide import ask_agroguide, load_kaggle_disease_records
from agroinvisible import (
    OUTCOME_EARLY_STRESS,
    OUTCOME_INSUFFICIENT_QUALITY,
    OUTCOME_NO_MAJOR_CHANGE,
    OUTCOME_SIGNIFICANT_CHANGE,
    compare_plant_images,
)
from agroscan_ml import analyze_uploaded_leaf, interpret_model_prediction, load_trained_detector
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

        # Custom topics (watering, yellowing, Kannada crop lookup, and other-crop prompt)
        water_reply = ask_agroguide("How often should I water?", scan_result=sample_scan, language="en", use_cloud_if_configured=False)
        self.assertIn("soil line", water_reply["answer"].lower())

        kn_crop_reply = ask_agroguide("ಟೊಮೇಟೊ ಅರ್ಲಿ ಬ್ಲೈಟ್ ಲಕ್ಷಣ ಏನು?", scan_result=None, language="kn", use_cloud_if_configured=False)
        self.assertIn("ಟೊಮೇಟೊ", kn_crop_reply["answer"])

        other_crop_reply = ask_agroguide("Tell me about potato late blight", scan_result=sample_scan, language="en", use_cloud_if_configured=False)
        self.assertIn("Potato", other_crop_reply["answer"])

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

        low_conf_result = interpret_model_prediction(
            {
                "predictions": [
                    {"rawClass": "Tomato___Early_blight", "probability": 28.0},
                    {"rawClass": "Potato___Early_blight", "probability": 24.0},
                ],
                "diseasedProbabilitySum": 55.0,
                "healthyProbabilitySum": 30.0,
                "backgroundProbability": 15.0,
                "sharpness": 45.0,
                "qualityMetrics": {"foliageRatio": 0.65, "centerFoliageRatio": 0.65, "greenRatio": 0.48, "flatUiRatio": 0.05, "gridLineCount": 0, "meanLuminance": 120.0},
                "lesionMetrics": {"brownLesionRatio": 0.01, "yellowChlorosisRatio": 0.01, "whitePowderyRatio": 0.0, "overallLesionRatio": 0.02},
            },
            file_name="ambiguous_leaf.jpg",
            language="en",
        )
        self.assertTrue(low_conf_result["is_clear_image"])
        self.assertTrue(low_conf_result["is_uncertain"])
        self.assertEqual(low_conf_result["status_tone"], "uncertain")
        self.assertFalse(low_conf_result["has_verified_treatment"])

        corrupt_result = analyze_uploaded_leaf(b"not-an-image", "corrupt.webp", self.model, self.class_names, language="en")
        self.assertFalse(corrupt_result["is_clear_image"])
        self.assertEqual(corrupt_result["image_quality_issue"], "unsupported")

    def test_python_stress_fingerprint_pipeline_handles_clear_and_dark_images(self):
        import sys
        from PIL import Image

        ml_dir = str(self.root / "ml")
        if ml_dir not in sys.path:
            sys.path.insert(0, ml_dir)
        from predict_leaf import predict_image

        healthy_path = self.root / "public" / "images" / "sample-healthy-leaf.jpg"
        raw_fp = predict_image(self.model, self.class_names, healthy_path).get("stressFingerprint")
        self.assertIsNotNone(raw_fp)
        self.assertEqual(raw_fp["featureVersion"], "1.0")
        self.assertEqual(raw_fp["status"], "available")
        self.assertTrue(raw_fp["quality"]["leafDetected"])
        self.assertGreater(raw_fp["features"]["greenRatio"], 0.1)

        from predict_leaf import compute_quality_metrics, compute_stress_fingerprint

        dark = Image.new("RGB", (128, 128), (12, 12, 12))
        q_dark = compute_quality_metrics(dark)
        fp_dark = compute_stress_fingerprint(dark, q_dark, sharpness=0.0)
        self.assertEqual(fp_dark["status"], "unavailable")
        self.assertIsNone(fp_dark["features"]["greenRatio"])

    def test_voice_assistant_helpers_and_streamlit_app_pages_render_cleanly(self):
        self.assertEqual(get_speech_locale("kn"), "kn-IN")
        self.assertEqual(get_speech_locale("en"), "en-US")
        widget_html = build_voice_widget_html(language="kn", latest_answer="ಟೊಮೇಟೊ ಎಲೆಗೆ ಬುಡದಲ್ಲಿ ನೀರು ಹಾಕಿ.")
        self.assertIn("kn-IN", widget_html)
        self.assertIn("ಮೈಕ್ರೊಫೋನ್", widget_html)

        at = AppTest.from_file(str(self.root / "streamlit_app.py"), default_timeout=45)
        at.run()
        self.assertFalse(at.exception)
        # Verify no left sidebar sections, Soil AI, or Farmer Dashboard remain
        self.assertEqual(len(at.sidebar), 0)
        btn_keys = [b.key for b in at.button]
        self.assertNotIn("top_nav_soil", btn_keys)
        self.assertNotIn("Soil AI", [b.label for b in at.button])
        self.assertNotIn("top_nav_dashboard", btn_keys)
        self.assertNotIn("Farmer Dashboard", [b.label for b in at.button])

        # Navigate across top navigation bar buttons (including AgroTraffic & Farm Supplies)
        for key in [
            "top_nav_traffic",
            "top_nav_scan",
            "top_nav_signal",
            "top_nav_invisible",
            "top_nav_tracker",
            "top_nav_supplies",
            "top_nav_history",
            "top_nav_voice",
            "top_nav_learn",
            "top_nav_guide",
            "top_nav_home",
            "top_cta_scan",
        ]:
            at.button(key=key).click().run()
            self.assertFalse(at.exception, f"Top nav page {key} raised an unexpected Streamlit exception")

        # Open AgroTraffic before any scan to verify missing-scan handling cleanly
        at.button(key="top_nav_traffic").click().run()
        self.assertFalse(at.exception)
        self.assertIn("traffic_go_scan", [b.key for b in at.button])

        # Scan two leaves inside the existing Plant Scanner and verify AgroSignal & AgroTraffic appear in scan results, History, & AgroTraffic page
        at.button(key="top_nav_scan").click().run()
        self.assertFalse(at.exception)
        at.button(key="sample_healthy").click().run()
        self.assertFalse(at.exception)
        at.button(key="sample_early-blight").click().run()
        self.assertFalse(at.exception)
        scan_markdown = "\n".join(m.value for m in at.markdown)
        self.assertIn("AgroSignal AI", scan_markdown)
        self.assertIn("Plant Stress Fingerprint", scan_markdown)
        self.assertIn("AgroTraffic", scan_markdown)
        self.assertIn("Model Prediction", scan_markdown)
        self.assertIn("btn_jump_scan_to_supplies_latest_scan", [b.key for b in at.button])

        # Open Find Farm Supplies from scan result & verify linked context + non-prescription warning + PPQS chip check
        at.button(key="btn_jump_scan_to_supplies_latest_scan").click().run()
        self.assertFalse(at.exception)
        self.assertIn("sup_search_btn", [b.key for b in at.button])
        at.button(key="sup_chip_Paraquat").click().run()
        self.assertFalse(at.exception)
        sup_errs = "\n".join(e.value for e in at.error)
        self.assertIn("BANNED IN INDIA", sup_errs)

        # Open dedicated AgroTraffic page after scans and verify side-by-side display & history reuse
        at.button(key="top_nav_traffic").click().run()
        self.assertFalse(at.exception)
        traffic_headers = "\n".join(h.value for h in at.header)
        traffic_markdown = "\n".join(m.value for m in at.markdown)
        self.assertIn("AgroTraffic", traffic_headers)
        self.assertIn("Model Prediction", traffic_markdown)
        self.assertIn("General Plant-Health Guidance", traffic_markdown)
        self.assertIn("traffic_history_pick", [s.key for s in at.selectbox])

        at.button(key="top_nav_history").click().run()
        self.assertFalse(at.exception)
        hist_headers = "\n".join(h.value for h in at.header)
        hist_markdown = "\n".join(m.value for m in at.markdown)
        self.assertIn("Scan History", hist_headers)
        self.assertNotIn("Farmer Dashboard", hist_headers)
        self.assertNotIn("Farmer Dashboard", hist_markdown)
        self.assertIn("AgroSignal AI", hist_markdown)

        # Open AgroSignal from top bar and test sample extract + two-photo compare mode
        at.button(key="top_nav_signal").click().run()
        self.assertFalse(at.exception)
        at.button(key="asig_sample_healthy").click().run()
        self.assertFalse(at.exception)
        at.radio(key="asig_cmp_mode").set_value("two_photos").run()
        self.assertFalse(at.exception)
        at.button(key="asig_cmp_diff").click().run()
        self.assertFalse(at.exception)

        # Open AgroInvisible AI from top bar and trigger built-in sample comparison
        at.button(key="top_nav_invisible").click().run()
        self.assertFalse(at.exception)
        at.button(key="ai_inv_sample_stress").click().run()
        self.assertFalse(at.exception)

        # Open Weather & Field Check-In from top bar and verify Karnataka 31-district selector, overview, check-in taps, persistence & retry state
        at.button(key="top_nav_tracker").click().run()
        self.assertFalse(at.exception)
        wf_text = "\n".join([h.value for h in at.header] + [m.value for m in at.markdown])
        self.assertIn("Today's Weather & Field Check-In", wf_text)
        btn_keys_trk = [b.key for b in at.button]
        self.assertIn("wf_district_btn", btn_keys_trk)
        self.assertIn("wf_all31_refresh_btn", btn_keys_trk)
        self.assertEqual(len(at.selectbox(key="wf_district_select").options), 31)
        # Verify typed location & district choice persist across page switches
        at.text_input(key="wf_manual_loc_input").input("Mysuru").run()
        at.button(key="top_nav_learn").click().run()
        self.assertFalse(at.exception)
        at.button(key="top_nav_tracker").click().run()
        self.assertFalse(at.exception)
        self.assertEqual(at.text_input(key="wf_manual_loc_input").value, "Mysuru")
        at.text_input(key="wf_manual_loc_input").input("").run()
        at.button(key="wf_check_btn").click().run()
        self.assertFalse(at.exception)
        btn_keys_after = [b.key for b in at.button]
        self.assertIn("wf_retry_btn", btn_keys_after)
        self.assertIn("wf_lang_kn", btn_keys_after)
        self.assertIn("ci_tap_obs_0", btn_keys_after)
        wf_after_text = "\n".join(m.value for m in at.markdown)
        self.assertIn("Pick a place or town first", wf_after_text)

        # Open AgroGuide AI and submit a custom farmer prompt cleanly
        at.button(key="top_nav_guide").click().run()
        self.assertFalse(at.exception)
        at.text_input[0].input("How often should I water tomato plants?").run()
        at.button(key="guide_prompt_0").click().run()
        self.assertFalse(at.exception)

        # Switch language to Kannada via top-bar language toggle & verify Home search persistence
        at.button(key="top_lang_toggle").click().run()
        self.assertFalse(at.exception)
        at.button(key="top_nav_home").click().run()
        self.assertFalse(at.exception)
        at.text_input(key="home_kaggle_lib_search").input("Tomato").run()
        at.button(key="top_nav_learn").click().run()
        self.assertFalse(at.exception)
        at.button(key="top_nav_home").click().run()
        self.assertFalse(at.exception)
        self.assertEqual(at.text_input(key="home_kaggle_lib_search").value, "Tomato")

    def test_agroinvisible_comparison_handles_quality_formats_and_stress_levels(self):
        import io
        import numpy as np
        from PIL import Image

        healthy_bytes = (self.root / "public" / "images" / "sample-healthy-leaf.jpg").read_bytes()
        blight_bytes = (self.root / "public" / "images" / "sample-early-blight.jpg").read_bytes()

        # 1. Missing image handled safely
        missing_res = compare_plant_images(healthy_bytes, None)
        self.assertEqual(missing_res["outcome"], OUTCOME_INSUFFICIENT_QUALITY)
        self.assertFalse(missing_res["is_assessable"])

        # 2. Invalid file format & corrupt bytes handled safely
        bad_fmt = compare_plant_images(healthy_bytes, b"not-an-image", file1_name="a.jpg", file2_name="notes.txt")
        self.assertEqual(bad_fmt["outcome"], OUTCOME_INSUFFICIENT_QUALITY)
        self.assertFalse(bad_fmt["is_assessable"])

        # 3. Blurry/blank non-foliage image fails quality check honestly
        blank_img = Image.new("RGB", (200, 200), (240, 240, 240))
        blank_buf = io.BytesIO()
        blank_img.save(blank_buf, format="PNG")
        blank_res = compare_plant_images(healthy_bytes, blank_buf.getvalue(), file1_name="h.jpg", file2_name="blank.png")
        self.assertEqual(blank_res["outcome"], OUTCOME_INSUFFICIENT_QUALITY)

        # 4. Identical healthy leaf baseline -> No major visual change detected
        same_res = compare_plant_images(healthy_bytes, healthy_bytes, file1_name="d1.jpg", file2_name="d3.jpg")
        self.assertTrue(same_res["is_assessable"])
        self.assertEqual(same_res["outcome"], OUTCOME_NO_MAJOR_CHANGE)
        self.assertEqual(same_res["metrics"]["mean_rgb_diff_pct"], 0.0)
        self.assertIn("RGB", same_res["explanation_en"])
        self.assertTrue(len(same_res["explanation_kn"]) > 10)

        # 5. Subtle early yellowing patch on healthy leaf -> Possible early visual stress
        with Image.open(io.BytesIO(healthy_bytes)) as base_img:
            arr = np.asarray(base_img.convert("RGB").resize((256, 256)), dtype=np.uint8).copy()
        # Shift a localized ~14% patch toward mild chlorotic yellow while keeping leaf realistic
        arr[80:160, 80:155, 0] = np.clip(arr[80:160, 80:155, 0].astype(int) + 75, 0, 255).astype(np.uint8)
        arr[80:160, 80:155, 1] = np.clip(arr[80:160, 80:155, 1].astype(int) + 55, 0, 255).astype(np.uint8)
        arr[80:160, 80:155, 2] = np.clip(arr[80:160, 80:155, 2].astype(int) - 35, 0, 255).astype(np.uint8)
        early_buf = io.BytesIO()
        Image.fromarray(arr).save(early_buf, format="JPEG")
        early_res = compare_plant_images(healthy_bytes, early_buf.getvalue(), file1_name="d1.jpg", file2_name="d2.jpg")
        self.assertTrue(early_res["is_assessable"])
        self.assertIn(early_res["outcome"], {OUTCOME_EARLY_STRESS, OUTCOME_SIGNIFICANT_CHANGE})

        # 6. Healthy leaf vs Early Blight leaf -> Significant visual change detected + heatmap PNG
        sig_res = compare_plant_images(healthy_bytes, blight_bytes, file1_name="d1.jpg", file2_name="d5.jpg")
        self.assertTrue(sig_res["is_assessable"])
        self.assertEqual(sig_res["outcome"], OUTCOME_SIGNIFICANT_CHANGE)
        self.assertIsNotNone(sig_res["heatmap_png_bytes"])
        self.assertTrue(sig_res["heatmap_png_bytes"].startswith(b"\x89PNG"))
        self.assertIn("expert", " ".join(sig_res["recommendations_en"]).lower())

    def test_agrosignal_fingerprint_sqlite_comparison_and_error_handling(self):
        import tempfile
        from PIL import Image

        from agrosignal import (
            CATEGORY_CHANGED,
            CATEGORY_NEEDS_CHECK,
            CATEGORY_SIMILAR,
            FEATURE_NAMES,
            check_runtime_dependencies,
            compare_fingerprints,
            delete_observation,
            generate_stress_fingerprint,
            list_observations,
            save_observation,
        )

        deps = check_runtime_dependencies()
        self.assertIn("backend", deps)

        # 1. Sample leaf fingerprint extraction & [0, 1] normalization
        healthy_bytes = (self.root / "public" / "images" / "sample-healthy-leaf.jpg").read_bytes()
        blight_bytes = (self.root / "public" / "images" / "sample-early-blight.jpg").read_bytes()

        fp_healthy = generate_stress_fingerprint(healthy_bytes)
        self.assertEqual(fp_healthy["status"], "ok")
        self.assertEqual(fp_healthy["feature_names"], FEATURE_NAMES)
        self.assertEqual(len(fp_healthy["vector"]), 6)
        for name in FEATURE_NAMES:
            val = fp_healthy["features"][name]
            self.assertIsNotNone(val)
            self.assertGreaterEqual(val, 0.0)
            self.assertLessEqual(val, 1.0)

        fp_blight = generate_stress_fingerprint(blight_bytes)
        self.assertEqual(fp_blight["status"], "ok")
        self.assertGreater(fp_blight["features"]["spot_coverage"], fp_healthy["features"]["spot_coverage"])

        # 2. Error handling: invalid image, dark/blurry image, unsuitable background
        bad_res = generate_stress_fingerprint(b"invalid-bytes")
        self.assertEqual(bad_res["status"], "invalid_image")
        self.assertEqual(bad_res["vector"], [])

        dark_res = generate_stress_fingerprint(Image.new("RGB", (180, 180), (8, 8, 8)))
        self.assertEqual(dark_res["status"], "blurry_or_dark")

        wall_res = generate_stress_fingerprint(Image.new("RGB", (180, 180), (225, 225, 225)))
        self.assertEqual(wall_res["status"], "unsuitable_background")

        # 3. Comparison logic across the three farmer-friendly outcomes
        same_cmp = compare_fingerprints(fp_healthy, fp_healthy)
        self.assertTrue(same_cmp["comparable"])
        self.assertEqual(same_cmp["category"], "Similar visible pattern")
        self.assertEqual(same_cmp["changed_features"], [])

        diff_cmp = compare_fingerprints(fp_healthy, fp_blight)
        self.assertTrue(diff_cmp["comparable"])
        self.assertEqual(diff_cmp["category"], "Visible pattern changed")
        self.assertGreaterEqual(len(diff_cmp["changed_features"]), 1)

        bad_cmp = compare_fingerprints(fp_healthy, dark_res)
        self.assertFalse(bad_cmp["comparable"])
        self.assertEqual(bad_cmp["category"], "Image needs another inspection")

        # 4. SQLite storage + retrieval + deletion + missing-plant error guard
        with tempfile.TemporaryDirectory() as tmpdir:
            db_file = Path(tmpdir) / "test_agrosignal.db"
            bad_save = save_observation("", "Tomato", "2026-12-01", fp_healthy, db_path=db_file)
            self.assertFalse(bad_save["ok"])

            save1 = save_observation(
                "Plot-A-Tomato-1",
                "Tomato",
                "2026-12-01",
                fp_healthy,
                disease_prediction="Tomato: Healthy (95%)",
                file_name="day1.jpg",
                db_path=db_file,
            )
            self.assertTrue(save1["ok"])

            save2 = save_observation(
                "Plot-A-Tomato-1",
                "Tomato",
                "2026-12-04",
                fp_blight,
                disease_prediction="Tomato: Early blight (84%)",
                file_name="day4.jpg",
                db_path=db_file,
            )
            self.assertTrue(save2["ok"])

            listed = list_observations(plant_id="Plot-A-Tomato-1", db_path=db_file)
            self.assertTrue(listed["ok"])
            self.assertEqual(len(listed["records"]), 2)
            self.assertEqual(listed["records"][0]["image_date"], "2026-12-04")

            del_res = delete_observation(save1["id"], db_path=db_file)
            self.assertTrue(del_res["ok"])
            listed_after = list_observations(plant_id="Plot-A-Tomato-1", db_path=db_file)
            self.assertEqual(len(listed_after["records"]), 1)

    def test_agrotraffic_light_states_and_unclear_guard(self):
        from agroscan_ml import analyze_uploaded_leaf, load_trained_detector
        from agrotraffic import (
            HIGH_CONCERN_CONFIDENCE,
            MIN_CONFIDENT_CONFIDENCE,
            compute_agro_traffic_light,
            highlight_affected_leaf_areas,
        )

        # 1. Exact threshold boundary checks (EN & KN)
        tl_green = compute_agro_traffic_light(
            scan_result={"is_clear_image": True, "is_uncertain": False, "status_tone": "healthy", "confidence": 92},
            language="en",
        )
        self.assertEqual(tl_green["color"], "green")
        self.assertEqual(tl_green["headline"], "No major visible symptoms detected.")

        tl_unclear = compute_agro_traffic_light(
            scan_result={"is_clear_image": False, "status_tone": "healthy", "confidence": 90},
            language="en",
        )
        self.assertEqual(tl_unclear["color"], "yellow")
        self.assertEqual(tl_unclear["headline"], "Unable to determine – please scan again.")

        tl_low_conf = compute_agro_traffic_light(
            scan_result={"is_clear_image": True, "is_uncertain": True, "possible_disease": "Early blight", "confidence": MIN_CONFIDENT_CONFIDENCE - 1},
            language="en",
        )
        self.assertEqual(tl_low_conf["color"], "yellow")
        self.assertEqual(tl_low_conf["headline"], "Unable to determine – please scan again.")

        tl_mild = compute_agro_traffic_light(
            scan_result={"is_clear_image": True, "is_uncertain": False, "status_tone": "warning", "possible_disease": "Early blight", "confidence": MIN_CONFIDENT_CONFIDENCE},
            language="en",
        )
        self.assertEqual(tl_mild["color"], "yellow")
        self.assertEqual(tl_mild["headline"], "Attention needed. Monitor this plant.")

        tl_red = compute_agro_traffic_light(
            scan_result={"is_clear_image": True, "is_uncertain": False, "status_tone": "warning", "possible_disease": "Early blight", "confidence": HIGH_CONCERN_CONFIDENCE},
            language="en",
        )
        self.assertEqual(tl_red["color"], "red")
        self.assertEqual(tl_red["headline"], "Important: This plant needs further attention.")
        self.assertEqual(tl_red["detected_disease"], "Early blight")

        tl_red_kn = compute_agro_traffic_light(
            scan_result={"is_clear_image": True, "is_uncertain": False, "status_tone": "warning", "possible_disease": "Early blight", "confidence": 85},
            language="kn",
        )
        self.assertEqual(tl_red_kn["color"], "red")
        self.assertIn("ಮುಖ್ಯ:", tl_red_kn["headline"])

        # 2. Missing / corrupt image highlight safety
        self.assertFalse(highlight_affected_leaf_areas(None)["ok"])
        self.assertFalse(highlight_affected_leaf_areas(b"not-an-image")["ok"])

        # 3. End-to-end verification with real trained ResNet-34 checkpoint predictions
        model, class_names = load_trained_detector()
        healthy_path = sorted((self.root / "data" / "kaggle" / "eval_plantvillage" / "Tomato_Early_blight").parent.glob("Potato___healthy/*.jpg"))[0]
        blight_path = sorted((self.root / "data" / "kaggle" / "eval_plantvillage" / "Tomato_Early_blight").glob("*.jpg"))[0]

        healthy_scan = analyze_uploaded_leaf(healthy_path.read_bytes(), healthy_path.name, model, class_names, language="en")
        tl_real_healthy = compute_agro_traffic_light(scan_result=healthy_scan, language="en")
        self.assertEqual(tl_real_healthy["color"], "green")
        self.assertEqual(tl_real_healthy["headline"], "No major visible symptoms detected.")

        blight_bytes = blight_path.read_bytes()
        blight_scan = analyze_uploaded_leaf(blight_bytes, blight_path.name, model, class_names, language="en")
        tl_real_blight = compute_agro_traffic_light(scan_result=blight_scan, language="en")
        self.assertEqual(tl_real_blight["color"], "red")
        self.assertEqual(tl_real_blight["headline"], "Important: This plant needs further attention.")
        hl_res = highlight_affected_leaf_areas(blight_bytes)
        self.assertTrue(hl_res["ok"])

    def test_weather_and_field_checkin_setup_reminders_and_sqlite(self):
        import tempfile
        from datetime import date, timedelta
        from pathlib import Path
        from unittest.mock import MagicMock, patch

        import requests

        from weather_checkin import (
            _parse_lat_lon,
            build_cautious_weather_reminders,
            build_location_helper_widget_html,
            build_weather_speech_widget_html,
            clear_weather_cache,
            delete_monitored_field,
            describe_wmo_code,
            fetch_weather_and_forecast,
            fetch_weather_for_coordinates,
            format_weather_snapshot,
            geocode_location,
            get_weather_api_config,
            is_checkin_due,
            list_field_checkins,
            list_monitored_fields,
            log_field_checkin,
            save_monitored_field,
            update_field_monitoring,
        )

        # Verify Open-Meteo keyless config, WMO mapping, GPS parser, & speech / location widgets
        clear_weather_cache()
        cfg = get_weather_api_config()
        self.assertTrue(cfg["configured"])
        self.assertEqual(cfg["provider"], "Open-Meteo")
        self.assertEqual(describe_wmo_code(61)["kind"], "rain")
        self.assertIn("ಮಳೆ", describe_wmo_code(61)["kn"])
        self.assertEqual(_parse_lat_lon("12.5218,76.8951"), (12.5218, 76.8951))
        self.assertIsNone(_parse_lat_lon("Mandya"))

        tts_kn = build_weather_speech_widget_html("ಇಂದು ಮಳೆ ಬರಬಹುದು", language="kn")
        self.assertIn("kn-IN", tts_kn)
        self.assertIn("speechSynthesis", tts_kn)
        loc_kn = build_location_helper_widget_html(language="kn")
        self.assertIn("geolocation", loc_kn)
        self.assertIn("gps_denied", loc_kn)
        self.assertIn("kn-IN", loc_kn)

        # 1. Empty input validation & separate timeout / network / no_matching_place handling (never sample weather!)
        empty_res = fetch_weather_and_forecast("", language="en")
        self.assertFalse(empty_res["ok"])
        self.assertEqual(empty_res["error_type"], "empty_location")
        self.assertNotIn("current", empty_res)

        mock_empty_geo = MagicMock()
        mock_empty_geo.status_code = 200
        mock_empty_geo.raise_for_status.return_value = None
        mock_empty_geo.json.return_value = {"results": []}
        with patch("weather_checkin.requests.get", return_value=mock_empty_geo):
            nf = fetch_weather_and_forecast("NowhereVillageXYZ", language="en", use_cache=False)
            self.assertFalse(nf["ok"])
            self.assertEqual(nf["error_type"], "no_matching_place")
            self.assertNotIn("current", nf)

        with patch("weather_checkin.requests.get", side_effect=requests.Timeout("read timed out")):
            to_res = fetch_weather_and_forecast("Mandya", language="en", use_cache=False)
            self.assertFalse(to_res["ok"])
            self.assertEqual(to_res["error_type"], "timeout")

        with patch("weather_checkin.requests.get", side_effect=requests.ConnectionError("dns failure")):
            ne_res = fetch_weather_and_forecast("Mandya", language="en", use_cache=False)
            self.assertFalse(ne_res["ok"])
            self.assertEqual(ne_res["error_type"], "api_network_error")

        # 2. Multi-match geocoding + Open-Meteo forecast + attribution + cache reuse & use_cache=False retry
        mock_geo = MagicMock()
        mock_geo.status_code = 200
        mock_geo.raise_for_status.return_value = None
        mock_geo.json.return_value = {
            "results": [
                {"name": "Mandya", "admin1": "Karnataka", "country": "India", "latitude": 12.5223, "longitude": 76.8975},
                {"name": "Mandya", "admin1": "Haryana", "country": "India", "latitude": 28.9707, "longitude": 77.1869},
            ]
        }
        mock_forecast = MagicMock()
        mock_forecast.status_code = 200
        mock_forecast.raise_for_status.return_value = None
        mock_forecast.json.return_value = {
            "timezone": "Asia/Kolkata",
            "current": {
                "temperature_2m": 26.4,
                "apparent_temperature": 28.0,
                "relative_humidity_2m": 84,
                "precipitation": 2.4,
                "weather_code": 61,
                "wind_speed_10m": 11.2,
            },
            "daily": {
                "time": ["2026-12-04", "2026-12-05", "2026-12-06"],
                "weather_code": [61, 63, 2],
                "temperature_2m_max": [28.0, 26.5, 29.0],
                "temperature_2m_min": [19.5, 19.0, 18.8],
                "precipitation_sum": [4.2, 6.5, 0.0],
                "precipitation_probability_max": [75, 80, 15],
            },
        }
        clear_weather_cache()
        with patch("weather_checkin.requests.get", side_effect=[mock_geo, mock_forecast]) as patched_get:
            wx = fetch_weather_and_forecast("Mandya", language="en", use_cache=True)
            self.assertTrue(wx["ok"])
            self.assertEqual(wx["provider"], "Open-Meteo")
            self.assertIn("Open-Meteo", wx["attribution"])
            self.assertTrue(wx["last_updated"])
            self.assertEqual(wx["location"], "Mandya, Karnataka, India")
            self.assertEqual(len(wx["candidates"]), 2)
            self.assertEqual(wx["current"]["humidity_pct"], 84)
            self.assertGreaterEqual(len(wx["forecast"]), 3)
            rems = build_cautious_weather_reminders(wx, language="en")
            self.assertTrue(any("do not confirm a disease" in r["body"].lower() for r in rems))
            wx_snapshot_sum, wx_snapshot_json = format_weather_snapshot(wx)
            self.assertIn("Mandya, Karnataka, India", wx_snapshot_sum)
            fs = wx["farmer_summary"]
            self.assertEqual(fs["tone"], "rain")
            self.assertEqual(fs["headline_en"], "Rain likely today")
            self.assertNotIn("humidity", fs["spoken_en"].lower())
            self.assertNotIn("precipitation", fs["spoken_en"].lower())
            self.assertNotIn("api", fs["spoken_en"].lower())
            self.assertIn("ಮಳೆ", fs["spoken_kn"])
            self.assertEqual(patched_get.call_count, 2)

            # Second call with same town uses cache (0 extra HTTP calls)
            wx_cached = fetch_weather_and_forecast("Mandya", language="en", use_cache=True)
            self.assertTrue(wx_cached["ok"])
            self.assertTrue(wx_cached["cached"])
            self.assertEqual(patched_get.call_count, 2)

        # Coordinate selection for second matching town bypasses cache when requested
        with patch("weather_checkin.requests.get", return_value=mock_forecast):
            wx_haryana = fetch_weather_for_coordinates(
                28.9707,
                77.1869,
                location_label="Mandya, Haryana, India",
                language="kn",
                use_cache=False,
            )
            self.assertTrue(wx_haryana["ok"])
            self.assertIn("ಮಂಡ್ಯ", wx_haryana["location"]) if False else self.assertEqual(wx_haryana["location"], "Mandya, Haryana, India")
            self.assertIn("ಮಳೆ", wx_haryana["farmer_summary"]["cond_kn"])

        # Direct geocode_location returns candidates cleanly
        with patch("weather_checkin.requests.get", return_value=mock_geo):
            geo_res = geocode_location("Mandya", use_cache=False)
            self.assertTrue(geo_res["ok"])
            self.assertEqual(len(geo_res["candidates"]), 2)

        # Verify all 31 official Karnataka districts list & Open-Meteo HQ weather integration
        from weather_checkin import (
            KARNATAKA_DISTRICTS,
            fetch_all_karnataka_districts_weather,
            fetch_karnataka_district_weather,
        )

        expected_31 = {
            "Bagalkote", "Ballari", "Belagavi", "Bengaluru Rural", "Bengaluru South",
            "Bengaluru Urban", "Bidar", "Chamarajanagar", "Chikkaballapur", "Chikkamagaluru",
            "Chitradurga", "Dakshina Kannada", "Davanagere", "Dharwad", "Gadag",
            "Hassan", "Haveri", "Kalaburagi", "Kodagu", "Kolar", "Koppal",
            "Mandya", "Mysuru", "Raichur", "Shivamogga", "Tumakuru", "Udupi",
            "Uttara Kannada", "Vijayanagara", "Vijayapura", "Yadgiri",
        }
        self.assertEqual(len(KARNATAKA_DISTRICTS), 31)
        self.assertEqual({d["district_en"] for d in KARNATAKA_DISTRICTS}, expected_31)

        clear_weather_cache()
        mock_bs_geo = MagicMock()
        mock_bs_geo.status_code = 200
        mock_bs_geo.raise_for_status.return_value = None
        mock_bs_geo.json.return_value = {
            "results": [
                {"name": "Closepet", "admin1": "Karnataka", "country": "India", "country_code": "IN", "latitude": 12.72181, "longitude": 77.28149}
            ]
        }
        with patch("weather_checkin.requests.get", side_effect=[mock_bs_geo, mock_forecast]):
            bs_wx = fetch_karnataka_district_weather("Bengaluru South", language="en", use_cache=True)
            self.assertTrue(bs_wx["ok"])
            self.assertEqual(bs_wx["district_en"], "Bengaluru South")
            self.assertEqual(bs_wx["hq_town_en"], "Ramanagara")
            self.assertIn("vary across taluks", bs_wx["variation_notice"].lower())
            self.assertIn("non-commercial prototype", bs_wx["license_notice"].lower())
            self.assertIn("Open-Meteo", bs_wx["attribution"])

        # Verify 31-district batch overview uses verified HQs, caches results, & fails honestly on network errors
        clear_weather_cache()
        mock_batch_payload = [
            {
                "current": {"temperature_2m": 25.0 + (i % 5), "precipitation": 0.0, "weather_code": 2, "wind_speed_10m": 8.0},
                "daily": {
                    "weather_code": [2, 61],
                    "temperature_2m_max": [29.0, 27.0],
                    "temperature_2m_min": [19.0, 18.5],
                    "precipitation_sum": [1.5 if i == 0 else 0.0, 2.0],
                    "precipitation_probability_max": [60 if i == 0 else 10, 50],
                },
            }
            for i in range(31)
        ]

        def _mock_ka_requests(url, params=None, timeout=10):
            resp = MagicMock()
            resp.status_code = 200
            resp.raise_for_status.return_value = None
            if "geocoding-api" in url:
                q_name = (params or {}).get("name", "Place")
                resp.json.return_value = {
                    "results": [
                        {
                            "name": q_name,
                            "admin1": "Karnataka",
                            "country": "India",
                            "country_code": "IN",
                            "latitude": 13.0,
                            "longitude": 76.5,
                        }
                    ]
                }
            else:
                resp.json.return_value = mock_batch_payload
            return resp

        with patch("weather_checkin.requests.get", side_effect=_mock_ka_requests) as p_ka:
            ov1 = fetch_all_karnataka_districts_weather(language="en", use_cache=True)
            self.assertTrue(ov1["ok"])
            self.assertEqual(ov1["total_districts"], 31)
            self.assertEqual(ov1["loaded_count"], 31)
            self.assertTrue(ov1["last_updated"])
            self.assertIn("Open-Meteo", ov1["attribution"])
            first_calls = p_ka.call_count
            ov2 = fetch_all_karnataka_districts_weather(language="en", use_cache=True)
            self.assertTrue(ov2["cached"])
            self.assertEqual(p_ka.call_count, first_calls)

        clear_weather_cache()
        with patch("weather_checkin.requests.get", side_effect=requests.Timeout("batch timeout")):
            ov_err = fetch_all_karnataka_districts_weather(language="kn", use_cache=False)
            self.assertFalse(ov_err["ok"])
            self.assertEqual(ov_err["error_type"], "timeout")
            self.assertEqual(ov_err["districts"], [])

        # 3. Persistent SQLite fields, Record field check-in (stage, photo, weather snapshot), & date order timeline
        sample_bytes = (self.root / "public" / "images" / "sample-healthy-leaf.jpg").read_bytes()
        with tempfile.TemporaryDirectory() as tmpdir:
            db_file = Path(tmpdir) / "test_weather_checkin.db"
            photo_dir = Path(tmpdir) / "photos"
            s1 = save_monitored_field("North Plot", "Tomato", "Mandya, IN", monitoring_enabled=True, reminders_enabled=True, reminder_frequency="Every 2 days", db_path=db_file)
            self.assertTrue(s1["ok"])
            fields = list_monitored_fields(db_path=db_file)["records"]
            self.assertEqual(len(fields), 1)
            self.assertTrue(is_checkin_due(fields[0]))

            d_early = (date.today() - timedelta(days=3)).isoformat()
            d_today = date.today().isoformat()
            ci_old = log_field_checkin(
                s1["id"],
                "Leaves look healthy & steady",
                crop_stage="Vegetative growth",
                note="Day 1 baseline",
                checkin_date=d_early,
                db_path=db_file,
            )
            self.assertTrue(ci_old["ok"])

            ci_new = log_field_checkin(
                None,
                "Checked leaves after wet or humid weather",
                crop_stage="Flowering",
                note="Spots absent after rain",
                weather_summary=wx_snapshot_sum,
                weather_snapshot_json=wx_snapshot_json,
                checkin_date=d_today,
                field_name="East Plot",
                crop_name="Chilli",
                location="Mandya, IN",
                photo_bytes=sample_bytes,
                photo_name="leaf_check.jpg",
                photo_dir=photo_dir,
                db_path=db_file,
            )
            self.assertTrue(ci_new["ok"])
            self.assertTrue(ci_new["photo_path"])

            newest_first = list_field_checkins(ascending=False, db_path=db_file)["records"]
            oldest_first = list_field_checkins(ascending=True, db_path=db_file)["records"]
            self.assertEqual(len(newest_first), 2)
            self.assertEqual(newest_first[0]["checkin_date"], d_today)
            self.assertEqual(oldest_first[0]["checkin_date"], d_early)
            self.assertEqual(newest_first[0]["crop_stage"], "Flowering")

            delete_monitored_field(s1["id"], db_path=db_file)
            delete_monitored_field(ci_new["field_id"], db_path=db_file)
            self.assertEqual(len(list_monitored_fields(db_path=db_file)["records"]), 0)

    def test_find_farm_supplies_nearby_shops_inventory_and_ppqs(self):
        import tempfile
        from datetime import datetime, timedelta, timezone
        from pathlib import Path
        from unittest.mock import MagicMock, patch

        import requests

        from farm_supplies import (
            PPQS_LIST_UPDATE_DATE,
            build_supplies_spoken_summary,
            check_ppqs_product_status,
            clear_supplies_cache,
            find_nearby_farm_shops,
            lookup_connected_shop_inventory,
            save_connected_shop_inventory_record,
        )

        # 1. Official PPQS/CIBRC status checks: registered, restricted, banned, unverified
        reg = check_ppqs_product_status("Mancozeb", language="en")
        self.assertTrue(reg["found"])
        self.assertEqual(reg["status"], "registered")
        self.assertEqual(reg["updated_date"], PPQS_LIST_UPDATE_DATE)

        rest = check_ppqs_product_status("Monocrotophos", language="en")
        self.assertEqual(rest["status"], "restricted")
        self.assertIn("RESTRICTED", rest["matches"][0]["category"])

        ban = check_ppqs_product_status("Paraquat", language="kn")
        self.assertEqual(ban["status"], "banned")
        self.assertIn("ನಿಷೇಧಿತ", ban["matches"][0]["category"])

        unk = check_ppqs_product_status("UnknownBrandXYZ123", language="en")
        self.assertFalse(unk["found"])
        self.assertEqual(unk["status"], "unverified")

        # 2. Connected shop inventory vs 'Call to confirm' & stale-stock threshold (>48h)
        with tempfile.TemporaryDirectory() as tmpdir:
            inv_db = Path(tmpdir) / "test_supplies.db"
            unconnected = lookup_connected_shop_inventory("osm:node:999", language="en", db_path=inv_db)
            self.assertFalse(unconnected["connected"])
            self.assertEqual(unconnected["stock_label"], "Call to confirm")

            now_iso = datetime.now(timezone.utc).isoformat(timespec="seconds")
            stale_iso = (datetime.now(timezone.utc) - timedelta(hours=72)).isoformat(timespec="seconds")
            save_connected_shop_inventory_record("osm:node:1", "Mandya Agro", "Mancozeb 75 WP", "Mancozeb", "In stock", "Partner POS", last_confirmed_at=now_iso, db_path=inv_db)
            save_connected_shop_inventory_record("osm:node:2", "Old Feed Co", "Mancozeb 75 WP", "Mancozeb", "In stock", "Partner POS", last_confirmed_at=stale_iso, db_path=inv_db)

            fresh = lookup_connected_shop_inventory("osm:node:1", product_query="Mancozeb", language="en", db_path=inv_db)
            self.assertTrue(fresh["connected"])
            self.assertFalse(fresh["stale"])
            self.assertIn("Confirmed stock", fresh["stock_label"])

            stale = lookup_connected_shop_inventory("osm:node:2", product_query="Mancozeb", language="en", db_path=inv_db)
            self.assertTrue(stale["connected"])
            self.assertTrue(stale["stale"])
            self.assertIn("Call to confirm", stale["stock_label"])

        # 3. Nearby shop lookup (Nominatim mock filtering preschools, timeout error, no-results, & TTS summary)
        clear_supplies_cache()
        mock_osm_resp = MagicMock()
        mock_osm_resp.status_code = 200
        mock_osm_resp.raise_for_status.return_value = None
        mock_osm_resp.json.return_value = [
            {
                "osm_type": "node",
                "osm_id": 1001,
                "class": "shop",
                "type": "agrarian",
                "name": "Kaveri Agro Center",
                "display_name": "Kaveri Agro Center, MC Road, Mandya, Karnataka",
                "lat": "12.5250",
                "lon": "76.8990",
                "extratags": {"phone": "+918232123456"},
            },
            {
                "osm_type": "node",
                "osm_id": 1002,
                "class": "amenity",
                "type": "kindergarten",
                "name": "Little Blossom Nursery",
                "display_name": "Little Blossom Nursery, Mandya",
                "lat": "12.5230",
                "lon": "76.8980",
                "extratags": {},
            },
        ]
        with tempfile.TemporaryDirectory() as tmpdir:
            inv_db = Path(tmpdir) / "test_supplies2.db"
            with patch("farm_supplies.requests.get", return_value=mock_osm_resp):
                sup_res = find_nearby_farm_shops(
                    12.5223, 76.89746, location_label="Mandya District — Mandya HQ",
                    radius_km=30, product_query="Paraquat", language="en", use_cache=False, db_path=inv_db,
                )
                self.assertTrue(sup_res["ok"])
                self.assertEqual(len(sup_res["shops"]), 1)
                self.assertEqual(sup_res["shops"][0]["name"], "Kaveri Agro Center")
                self.assertEqual(sup_res["shops"][0]["phone"], "+918232123456")
                self.assertEqual(sup_res["shops"][0]["inventory"]["stock_label"], "Call to confirm")
                self.assertEqual(sup_res["ppqs"]["status"], "banned")
                spoken = build_supplies_spoken_summary(sup_res, language="kn")
                self.assertIn("Kaveri Agro Center", spoken)
                self.assertIn("ನಿಷೇಧಿತ", spoken)

        clear_supplies_cache()
        with patch("farm_supplies.requests.get", side_effect=requests.Timeout("osm timeout")):
            err_res = find_nearby_farm_shops(12.5223, 76.89746, language="en", use_cache=False)
            self.assertFalse(err_res["ok"])
            self.assertEqual(err_res["error_type"], "timeout")
            self.assertEqual(err_res["shops"], [])

    def test_treatment_and_find_nearby_verified_flow(self):
        from streamlit.testing.v1 import AppTest
        from farm_supplies import (
            build_treatment_and_nearby_spoken_text,
            get_verified_crop_treatment_guidance,
        )

        # 1. Uncertain / low-confidence scan -> NO pesticide suggested
        unc_scan = {
            "is_clear_image": True,
            "is_uncertain": True,
            "status_tone": "uncertain",
            "confidence": 42,
            "plant_name": "Tomato",
            "possible_disease": "Tomato Early blight",
            "summary": "Low confidence visual match.",
        }
        unc_g = get_verified_crop_treatment_guidance(unc_scan, "Tomato", "Mandya", "en")
        self.assertEqual(unc_g["status"], "uncertain")
        self.assertFalse(unc_g["allow_products"])
        self.assertEqual(unc_g["products"], [])

        # 2. Healthy scan -> NO pesticide needed
        hl_scan = {
            "is_clear_image": True,
            "is_uncertain": False,
            "status_tone": "healthy",
            "confidence": 92,
            "plant_name": "Tomato",
            "possible_disease": "Tomato Healthy",
            "summary": "No disease spots.",
        }
        hl_g = get_verified_crop_treatment_guidance(hl_scan, "Tomato", "Mandya", "en")
        self.assertEqual(hl_g["status"], "healthy")
        self.assertFalse(hl_g["allow_products"])
        self.assertEqual(hl_g["products"], [])

        # 3. Clear Tomato Early Blight with confirmed crop -> verified PPQS/CIB&RC active ingredients
        eb_scan = {
            "is_clear_image": True,
            "is_uncertain": False,
            "status_tone": "warning",
            "confidence": 87,
            "plant_name": "Tomato",
            "possible_disease": "Tomato Early blight",
            "summary": "Dark concentric leaf spots spotted.",
            "symptoms": ["Concentric brown lesions"],
            "immediate_steps": ["Remove heavily affected lower leaves"],
            "prevention_steps": ["Use mulching and wider spacing"],
            "safety_guidance": {"people": "Wash hands", "edible_crops": "Observe PHI"},
            "timestamp": "2026-12-04 12:00:00",
            "file_name": "sample-early-blight.jpg",
        }
        ver_g = get_verified_crop_treatment_guidance(eb_scan, "Tomato", "Mandya", "en")
        self.assertEqual(ver_g["status"], "verified")
        self.assertTrue(ver_g["has_verified_label"])
        ings = [p["active_ingredient"] for p in ver_g["products"]]
        self.assertIn("Azoxystrobin + Difenoconazole", ings)
        self.assertIn("Mancozeb + Azoxystrobin", ings)
        for p in ver_g["products"]:
            self.assertEqual(p["approved_crop"], "Tomato")
            self.assertIn("ppqs.gov.in", p["source_url"])
            self.assertTrue(len(p["phi"]) > 5)
            self.assertTrue(len(p["ppe"]) > 20)
            combined_txt = f"{p['active_ingredient']} {p['phi']} {p['ppe']}".lower()
            self.assertNotIn("ml/l", combined_txt)
            self.assertNotIn("g/l", combined_txt)
            self.assertNotIn("spray every", combined_txt)

        # 4. Crop mismatch or viral disease -> exact "No verified pesticide recommendation available"
        mismatch_g = get_verified_crop_treatment_guidance(eb_scan, "Maize / Corn", "Mandya", "en")
        self.assertFalse(mismatch_g["has_verified_label"])
        self.assertEqual(mismatch_g["products"], [])
        self.assertEqual(mismatch_g["no_verified_message"], "No verified pesticide recommendation available")

        viral_scan = {**eb_scan, "possible_disease": "Tomato Tomato Yellow Leaf Curl Virus"}
        viral_g = get_verified_crop_treatment_guidance(viral_scan, "Tomato", "Mandya", "en")
        self.assertFalse(viral_g["has_verified_label"])
        self.assertEqual(viral_g["no_verified_message"], "No verified pesticide recommendation available")

        spoken_kn = build_treatment_and_nearby_spoken_text(
            get_verified_crop_treatment_guidance(eb_scan, "Tomato", "Mandya", "kn"),
            {"ok": True, "shops": [{"name": "Kaveri Agro", "distance_km": 2.4}]},
            language="kn",
        )
        self.assertIn("ದೃಢೀಕರಿಸಿದ ಬೆಳೆ", spoken_kn)
        self.assertIn("Kaveri Agro", spoken_kn)

        # 5. AppTest: requires Crop & Location confirmation before showing verified label + nearby button
        ap = AppTest.from_file(str(self.root / "streamlit_app.py"), default_timeout=45)
        ap.session_state["active_page"] = "scan"
        ap.session_state["latest_scan"] = eb_scan
        ap.run()
        self.assertEqual(len(ap.exception), 0, f"Unexpected exceptions: {ap.exception}")
        pre_md = " ".join(m.value for m in ap.markdown)
        self.assertIn("Treatment and Find Nearby", pre_md)
        self.assertNotIn("Azoxystrobin + Difenoconazole", pre_md)

        confirm_btns = [b for b in ap.button if b.key == "btn_confirm_treat_latest_scan"]
        self.assertEqual(len(confirm_btns), 1)
        confirm_btns[0].click().run()
        self.assertEqual(len(ap.exception), 0, f"Post-confirm exceptions: {ap.exception}")
        post_md = " ".join(m.value for m in ap.markdown)
        self.assertIn("Azoxystrobin + Difenoconazole", post_md)
        self.assertIn("Pre-Harvest Interval (PHI)", post_md)
        self.assertIn("Official PPQS / CIB&RC", post_md)
        self.assertTrue(any(b.key == "btn_treat_find_shops_latest_scan" for b in ap.button))

        # Switch confirmed crop to Maize -> exact "No verified pesticide recommendation available"
        crop_sels = [s for s in ap.selectbox if s.key == "treat_crop_sel_latest_scan"]
        crop_sels[0].select("Maize / Corn").run()
        ap.button(key="btn_confirm_treat_latest_scan").click().run()
        self.assertEqual(len(ap.exception), 0, f"Mismatch confirm exceptions: {ap.exception}")
        err_txt = " ".join(e.value for e in ap.error)
        self.assertIn("No verified pesticide recommendation available", err_txt)


if __name__ == "__main__":
    unittest.main()
