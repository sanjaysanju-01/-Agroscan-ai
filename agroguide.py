"""
AgroGuide AI — Bilingual (English & Kannada) farming & plant-care assistant
grounded on AgroScan AI disease detection results and synced Kaggle datasets.
"""

from __future__ import annotations

import csv
import json
import os
import re
from pathlib import Path
from typing import Any

import requests

ROOT_DIR = Path(__file__).resolve().parent
KAGGLE_GLOBAL_DIR = (
    ROOT_DIR
    / "data"
    / "kaggle"
    / "raw"
    / "abdulmaliklodhra__global-crop-disease-risk-prediction-and-solution"
)

CROP_KN_MAP = {
    "apple": "ಸೇಬು (Apple)",
    "blueberry": "ಬ್ಲೂಬೆರಿ (Blueberry)",
    "cherry": "ಚೆರ್ರಿ (Cherry)",
    "corn": "ಮೆಕ್ಕೆಜೋಳ (Corn)",
    "maize": "ಮೆಕ್ಕೆಜೋಳ (Maize)",
    "grape": "ದ್ರಾಕ್ಷಿ (Grape)",
    "grapes": "ದ್ರಾಕ್ಷಿ (Grapes)",
    "orange": "ಕಿತ್ತಳೆ (Orange)",
    "peach": "ಪೀಚ್ (Peach)",
    "pepper bell": "ದೊಣ್ಣೆ ಮೆಣಸಿನಕಾಯಿ (Bell Pepper)",
    "pepper": "ಮೆಣಸಿನಕಾಯಿ (Pepper)",
    "potato": "ಆಲೂಗಡ್ಡೆ (Potato)",
    "raspberry": "ರಾಸ್‌ಬೆರಿ (Raspberry)",
    "soybean": "ಸೋಯಾಬೀನ್ (Soybean)",
    "squash": "ಕುಂಬಳಕಾಯಿ (Squash)",
    "strawberry": "ಸ್ಟ್ರಾಬೆರಿ (Strawberry)",
    "tomato": "ಟೊಮೇಟೊ (Tomato)",
    "rice": "ಭತ್ತ (Rice)",
    "wheat": "ಗೋಧಿ (Wheat)",
}

DISEASE_KN_MAP = {
    "early blight": "ಅರ್ಲಿ ಬ್ಲೈಟ್ / ಆರಂಭಿಕ ಅಂಗಮಾರಿ (Early blight)",
    "late blight": "ಲೇಟ್ ಬ್ಲೈಟ್ / ತಡವಾದ ಅಂಗಮಾರಿ (Late blight)",
    "powdery mildew": "ಬೂದಿ ರೋಗ (Powdery mildew)",
    "bacterial spot": "ಬ್ಯಾಕ್ಟೀರಿಯಲ್ ಚುಕ್ಕೆ ರೋಗ (Bacterial spot)",
    "septoria leaf spot": "ಸೆಪ್ಟೋರಿಯಾ ಎಲೆ ಚುಕ್ಕೆ (Septoria leaf spot)",
    "leaf mold": "ಎಲೆ ಬೂಷ್ಟು (Leaf Mold)",
    "target spot": "ಟಾರ್ಗೆಟ್ ಸ್ಪಾಟ್ (Target Spot)",
    "spider mites two-spotted spider mite": "ಜೇಡ ನುಸಿ (Spider mites)",
    "tomato yellow leaf curl virus": "ಹಳದಿ ಎಲೆ ಸುರುಳಿ ವೈರಸ್ (Yellow Leaf Curl Virus)",
    "tomato mosaic virus": "ಮೊಸಾಯಿಕ್ ವೈರಸ್ (Mosaic virus)",
    "apple scab": "ಸೇಬು ಸ್ಕ್ಯಾಬ್ (Apple scab)",
    "black rot": "ಕಪ್ಪು ಕೊಳೆ ರೋಗ (Black rot)",
    "cedar apple rust": "ತುಕ್ಕು ರೋಗ (Cedar apple rust)",
    "common rust": "ಸಾಮಾನ್ಯ ತುಕ್ಕು ರೋಗ (Common rust)",
    "northern leaf blight": "ಉತ್ತರ ಎಲೆ ಅಂಗಮಾರಿ (Northern Leaf Blight)",
    "leaf scorch": "ಎಲೆ ಸುಡುವಿಕೆ (Leaf scorch)",
}


def format_crop_kn(crop_name: str) -> str:
    key = re.sub(r"\s+", " ", str(crop_name or "").lower()).strip()
    return CROP_KN_MAP.get(key, crop_name)


def format_disease_kn(disease_name: str) -> str:
    key = re.sub(r"\s+", " ", str(disease_name or "").lower()).strip()
    return DISEASE_KN_MAP.get(key, disease_name)


def load_env_values(env_path: Path | None = None) -> dict[str, str]:
    target = env_path or (ROOT_DIR / ".env")
    values: dict[str, str] = {}
    if not target.is_file():
        return values

    for raw_line in target.read_text(encoding="utf-8-sig").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        if line.startswith("export "):
            line = line[7:].strip()
        key, val = line.split("=", 1)
        key = key.strip()
        val = val.strip().strip('"').strip("'")
        if key:
            values[key] = val
    return values


def load_kaggle_disease_records() -> list[dict[str, str]]:
    """Loads verified crop-disease symptom and prevention records from local Kaggle CSVs."""
    records_by_key: dict[str, dict[str, str]] = {}

    symptoms_csv = KAGGLE_GLOBAL_DIR / "disease_knowledge_base_symptoms_controls.csv"
    solutions_csv = KAGGLE_GLOBAL_DIR / "crop_disease_solution_library.csv"

    if symptoms_csv.is_file():
        with symptoms_csv.open("r", encoding="utf-8-sig", newline="") as handle:
            for row in csv.DictReader(handle):
                crop = (row.get("crop_type") or "").strip()
                disease = (row.get("disease_name") or "").strip()
                if not crop or not disease:
                    continue
                key = f"{crop.lower()}::{disease.lower()}"
                records_by_key[key] = {
                    "crop_type": crop,
                    "disease_name": disease,
                    "disease_category": (row.get("disease_category") or "").strip(),
                    "symptoms": (row.get("symptoms") or "").strip(),
                    "affected_plant_part": (row.get("affected_plant_part") or "").strip(),
                    "biological_control": (row.get("biological_control") or "").strip(),
                    "chemical_control": (row.get("chemical_control") or "").strip(),
                    "prevention_method": (row.get("prevention_method") or "").strip(),
                    "advisory_note": "",
                }

    if solutions_csv.is_file():
        with solutions_csv.open("r", encoding="utf-8-sig", newline="") as handle:
            for row in csv.DictReader(handle):
                crop = (row.get("crop_type") or "").strip()
                disease = (row.get("disease_name") or "").strip()
                if not crop or not disease:
                    continue
                key = f"{crop.lower()}::{disease.lower()}"
                existing = records_by_key.get(
                    key,
                    {
                        "crop_type": crop,
                        "disease_name": disease,
                        "disease_category": (row.get("disease_category") or "").strip(),
                        "symptoms": (row.get("symptoms") or "").strip(),
                        "affected_plant_part": (row.get("affected_plant_part") or "").strip(),
                        "biological_control": (row.get("biological_control") or "").strip(),
                        "chemical_control": (row.get("chemical_control") or "").strip(),
                        "prevention_method": (row.get("prevention_method") or "").strip(),
                    },
                )
                existing["advisory_note"] = (row.get("farmer_advisory_note") or "").strip()
                records_by_key[key] = existing

    return list(records_by_key.values())


KANNADA_QUERY_ALIASES = {
    "ಟೊಮೇಟೊ": "tomato",
    "ಆಲೂಗಡ್ಡೆ": "potato",
    "ಭತ್ತ": "rice",
    "ಮೆಕ್ಕೆಜೋಳ": "corn maize",
    "ದ್ರಾಕ್ಷಿ": "grape",
    "ಕುಂಬಳ": "squash",
    "ಸೇಬು": "apple",
    "ಮೆಣಸಿನಕಾಯಿ": "pepper",
    "ಬೂದಿ": "powdery mildew",
    "ಅಂಗಮಾರಿ": "blight",
    "ಚುಕ್ಕೆ": "leaf spot",
    "ತುಕ್ಕು": "rust",
    "ಹಳದಿ": "yellow chlorosis",
    "ಕಂದು": "brown blight necrotic",
    "ನೀರು": "water moisture",
    "ಗೊಬ್ಬರ": "fertilizer nutrient soil",
    "ಕೀಟ": "pest mite aphid",
}


def _expand_multilingual_query(query: str) -> str:
    text = str(query or "")
    extras = [eng for kn, eng in KANNADA_QUERY_ALIASES.items() if kn in text]
    return f"{text} {' '.join(extras)}".strip()


def search_disease_records(
    records: list[dict[str, str]],
    query: str,
    limit: int = 3,
) -> list[dict[str, str]]:
    expanded = _expand_multilingual_query(query)
    tokens = [
        tok
        for tok in re.findall(r"[a-z0-9]+", expanded.lower())
        if len(tok) >= 3 and tok not in {"the", "and", "for", "with", "leaf", "plant", "how", "what", "why", "can"}
    ]
    if not tokens:
        return []

    scored: list[tuple[int, dict[str, str]]] = []
    for rec in records:
        haystack = " ".join(
            [
                rec.get("crop_type", ""),
                rec.get("disease_name", ""),
                rec.get("disease_category", ""),
                rec.get("symptoms", ""),
                rec.get("prevention_method", ""),
            ]
        ).lower()
        score = sum(2 for tok in tokens if tok in haystack)
        if score > 0:
            scored.append((score, rec))

    scored.sort(key=lambda item: item[0], reverse=True)
    return [item[1] for item in scored[:limit]]


def _is_usable_cloud_key(value: str | None) -> bool:
    if not value:
        return False
    lowered = value.strip().lower()
    return bool(lowered) and "your_" not in lowered and "_here" not in lowered


def _call_optional_cloud_llm(
    question: str,
    scan_result: dict[str, Any] | None,
    language: str,
    records: list[dict[str, str]],
) -> dict[str, str] | None:
    env_map = {**load_env_values(), **os.environ}
    provider = env_map.get("AI_PROVIDER", "auto").strip().lower()
    openai_key = env_map.get("OPENAI_API_KEY", "").strip()
    gemini_key = env_map.get("GEMINI_API_KEY", "").strip()

    use_openai = (provider in {"auto", "openai"}) and _is_usable_cloud_key(openai_key)
    use_gemini = (provider in {"auto", "gemini"}) and _is_usable_cloud_key(gemini_key)

    if not use_openai and not use_gemini:
        return None

    lang_note = (
        "Reply completely in clear, spoken-friendly Kannada (ಕನ್ನಡ), keeping standard English/botanical disease names in parentheses when helpful."
        if language == "kn"
        else "Reply in plain, farmer-friendly English (3 to 6 concise sentences)."
    )
    scan_json = json.dumps(scan_result, ensure_ascii=False) if scan_result else "None"
    kb_preview = json.dumps(search_disease_records(records, question, 2), ensure_ascii=False)

    system_prompt = (
        "You are AgroGuide AI, a cautious agricultural assistant inside AgroScan AI. "
        "Frame scan findings strictly as possible visual estimates rather than confirmed lab diagnoses. "
        "Prioritize low-risk physical care (soil-line watering, airflow, sanitation) first, never invent dosages, "
        "and advise following product labels and local agricultural extension guidance. "
        f"{lang_note}\n\nLatest leaf scan context: {scan_json}\nReference records: {kb_preview}"
    )

    try:
        if use_openai:
            resp = requests.post(
                "https://api.openai.com/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {openai_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": env_map.get("AI_MODEL", "gpt-4o-mini") or "gpt-4o-mini",
                    "temperature": 0.3,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": question},
                    ],
                },
                timeout=20,
            )
            if resp.ok:
                text = (
                    resp.json()
                    .get("choices", [{}])[0]
                    .get("message", {})
                    .get("content", "")
                    .strip()
                )
                if text:
                    return {"answer": text, "provider": "openai"}

        if use_gemini:
            model = env_map.get("AI_MODEL", "gemini-2.5-flash") or "gemini-2.5-flash"
            resp = requests.post(
                f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                headers={
                    "x-goog-api-key": gemini_key,
                    "Content-Type": "application/json",
                },
                json={
                    "systemInstruction": {"parts": [{"text": system_prompt}]},
                    "contents": [{"role": "user", "parts": [{"text": question}]}],
                    "generationConfig": {"temperature": 0.3},
                },
                timeout=20,
            )
            if resp.ok:
                parts = (
                    resp.json()
                    .get("candidates", [{}])[0]
                    .get("content", {})
                    .get("parts", [])
                )
                text = " ".join(str(p.get("text", "")) for p in parts).strip()
                if text:
                    return {"answer": text, "provider": "gemini"}
    except Exception:
        return None

    return None


def ask_agroguide(
    question: str,
    scan_result: dict[str, Any] | None = None,
    language: str = "en",
    use_cloud_if_configured: bool = True,
) -> dict[str, Any]:
    """
    Answers farmer questions using the latest AgroScan AI disease result and verified Kaggle records.
    Works offline via grounded rule logic and optionally uses OpenAI/Gemini when configured in .env.
    """
    is_kn = language == "kn"
    q = str(question or "").strip()
    if not q:
        return {
            "answer": (
                "ದಯವಿಟ್ಟು ನಿಮ್ಮ ಬೆಳೆ ಅಥವಾ ಎಲೆಯ ರೋಗದ ಕುರಿತು ಪ್ರಶ್ನೆಯನ್ನು ಟೈಪ್ ಮಾಡಿ ಅಥವಾ ಮಾತನಾಡಿ ಕೇಳಿ."
                if is_kn
                else "Please type or speak a question about your crop or leaf scan."
            ),
            "used_scan_context": False,
            "provider": "agroguide-local",
            "matched_records": [],
        }

    records = load_kaggle_disease_records()

    if use_cloud_if_configured:
        cloud_reply = _call_optional_cloud_llm(q, scan_result, language, records)
        if cloud_reply:
            return {
                "answer": cloud_reply["answer"],
                "used_scan_context": bool(scan_result and scan_result.get("is_clear_image", True)),
                "provider": cloud_reply["provider"],
                "matched_records": [],
            }

    q_lower = q.lower()
    expanded_q = _expand_multilingual_query(q).lower()
    asks_prevention = bool(
        re.search(r"\b(prevent|avoid|spread|airflow|protect|next)\b", q_lower)
        or re.search(r"ತಡೆಯ|ಹರಡ|ಗಾಳಿ|ರಕ್ಷಿ|ಮುಂದಿನ", q)
    )
    asks_safety = bool(
        re.search(r"\b(safe|pet|bee|pollinator|eat|edible|harvest|spray|dose)\b", q_lower)
        or re.search(r"ಸುರಕ್ಷಿ|ಜೇನು|ಸಾಕುಪ್ರಾಣಿ|ಆಹಾರ|ಸಿಂಪಡ|ಔಷಧ", q)
    )
    asks_treatment = bool(
        re.search(r"\b(treat|care|fix|cure|help|remedy|do)\b", q_lower)
        or re.search(r"ಚಿಕಿತ್ಸೆ|ಆರೈಕೆ|ಪರಿಹಾರ|ಮಾಡಬೇಕು|ಸರಿ", q)
    )
    asks_water = bool(
        re.search(r"\b(water|watering|irrigate|irrigation|moisture|rain|wet|dry|drought)\b", expanded_q)
        or "ನೀರು" in q
    )
    asks_yellow_soil = bool(
        re.search(r"\b(yellow|yellowing|chlorosis|pale|fertilizer|compost|nutrient|nitrogen|soil|manure)\b", expanded_q)
        or re.search(r"ಹಳದಿ|ಗೊಬ್ಬರ|ಮಣ್ಣು|ಪೋಷಕ", q)
    )
    asks_pests = bool(
        re.search(r"\b(pest|insect|bug|mite|aphid|whitefly|worm|caterpillar|curl)\b", expanded_q)
        or re.search(r"ಕೀಟ|ಹುಳು|ನುಸಿ|ಸುರುಳಿ", q)
    )
    asks_fingerprint = bool(
        re.search(r"\b(fingerprint|agrosignal|stress|spot coverage|texture|edge|vector|score)\b", q_lower)
        or re.search(r"ಫಿಂಗರ್|ಒತ್ತಡ|ಸೂಚಕ", q)
    )

    # First check if user specifically named a crop/disease in their prompt (e.g. asking about potato blight after scanning cherry)
    topic_matches = search_disease_records(records, q, limit=2)
    scan_crop_lower = str((scan_result or {}).get("plant_name") or "").lower()
    asked_other_crop = bool(
        topic_matches
        and scan_result
        and topic_matches[0]["crop_type"].lower() not in scan_crop_lower
        and any(tok in expanded_q for tok in topic_matches[0]["crop_type"].lower().split())
    )

    if asked_other_crop:
        top = topic_matches[0]
        if is_kn:
            answer = (
                f"ನೀವು ಕೇಳಿದ **{format_crop_kn(top['crop_type'])} — {format_disease_kn(top['disease_name'])}** ({top['disease_category']}) ಕುರಿತು ಮಾಹಿತಿ: "
                f"ಲಕ್ಷಣಗಳು: {top['symptoms']}. "
                f"ಸುರಕ್ಷಿತ ಆರೈಕೆ: {top['biological_control']}. ತಡೆಗಟ್ಟುವಿಕೆ: {top['prevention_method']}."
            )
        else:
            answer = (
                f"Regarding **{top['crop_type']} — {top['disease_name']}** ({top['disease_category']}): "
                f"Visible signs include {top['symptoms']}. "
                f"Low-risk care starts with {top['biological_control']}, and prevention focuses on {top['prevention_method']}."
            )
        return {
            "answer": answer,
            "used_scan_context": False,
            "provider": "agroguide-local",
            "matched_records": [f"{top['crop_type']}: {top['disease_name']}"],
        }

    # Check if a clear scan result exists
    if scan_result and scan_result.get("is_clear_image"):
        crop = scan_result.get("plant_name") or ("ಸಸ್ಯ" if is_kn else "the plant")
        disease = scan_result.get("possible_disease") or ""
        conf = scan_result.get("confidence")
        conf_str = f" ({conf}%)" if conf is not None else ""
        immediate = scan_result.get("immediate_steps") or []
        prevention = scan_result.get("prevention_steps") or []
        safety = scan_result.get("safety_guidance") or {}
        products = scan_result.get("product_options") or []

        if asks_fingerprint and scan_result.get("stress_fingerprint", {}).get("status") == "ok":
            feats = scan_result["stress_fingerprint"].get("features") or {}
            answer = (
                f"{crop} ಚಿತ್ರದ AgroSignal ದೃಶ್ಯ ಒತ್ತಡ ಸೂಚಕಗಳು (ಪ್ರಾಯೋಗಿಕ): ಹಳದಿ={feats.get('yellow_ratio', 0):.2f}, ಕಂದು={feats.get('brown_ratio', 0):.2f}, "
                f"ಚುಕ್ಕೆ ವ್ಯಾಪ್ತಿ={feats.get('spot_coverage', 0):.2f}, ವಿನ್ಯಾಸ={feats.get('texture_variation', 0):.2f}. ಒಂದೇ ಸಸ್ಯವನ್ನು ಒಂದೇ ಬೆಳಕಿನಲ್ಲಿ ಹೋಲಿಸಿ."
                if is_kn
                else f"Your {crop} scan's AgroSignal experimental visual indicators: yellow={feats.get('yellow_ratio', 0):.2f}, brown={feats.get('brown_ratio', 0):.2f}, "
                f"spot coverage={feats.get('spot_coverage', 0):.2f}, texture variation={feats.get('texture_variation', 0):.2f}. Compare repeat photos of the same plant under similar lighting."
            )
            return {"answer": answer, "used_scan_context": True, "provider": "agroguide-local", "matched_records": [f"{crop}: AgroSignal"]}

        if asks_water:
            answer = (
                f"{crop} ಸಸ್ಯಕ್ಕೆ ಸುರಕ್ಷಿತ ನೀರು ಹಾಕುವ ಕ್ರಮ: ಬೆಳಿಗ್ಗೆ ಸಮಯದಲ್ಲಿ ಎಲೆಗಳನ್ನು ಒದ್ದೆ ಮಾಡದೆ ಮಣ್ಣಿನ ಬುಡಕ್ಕೆ ಮಾತ್ರ ನೀರು ಹಾಕಿ. ಮಣ್ಣು ತೇವವಾಗಿದೆಯೇ ಎಂದು ಬೆರಳಿನಿಂದ ಪರೀಕ್ಷಿಸಿ ನಂತರವೇ ನೀರು ಕೊಡಿ."
                if is_kn
                else f"Safe watering advice for {crop}: water directly at the soil line in the early morning so leaves stay dry by midday, avoid overhead splashing, and check soil moisture before watering again."
            )
            return {"answer": answer, "used_scan_context": True, "provider": "agroguide-local", "matched_records": [f"{crop}: Watering"]}

        if asks_yellow_soil:
            answer = (
                f"{crop} ಎಲೆಗಳು ಹಳದಿಯಾಗುತ್ತಿದ್ದರೆ ಮಣ್ಣಿನ ನೀರಿನ ಬಸಿ (drainage), ಬೇರಿನ ತೇವಾಂಶ ಮತ್ತು ಸಾವಯವ ಕಾಂಪೋಸ್ಟ್/ಪೋಷಕಾಂಶ ಸಮತೋಲನವನ್ನು ಪರಿಶೀಲಿಸಿ. ಹೆಚ್ಚಿನ ಎಲೆಗಳು ಹಳದಿಯಾಗಿದ್ದರೆ ಸ್ಥಳೀಯ ಕೃಷಿ ಕೇಂದ್ರದಲ್ಲಿ ಮಣ್ಣು ಪರೀಕ್ಷೆ ಮಾಡಿಸಿ."
                if is_kn
                else f"If {crop} leaves are turning yellow, check soil drainage (overwatering often yellows lower leaves), gentle organic compost nutrition, and older shaded leaves. Test soil locally before applying strong fertilizers."
            )
            return {"answer": answer, "used_scan_context": True, "provider": "agroguide-local", "matched_records": [f"{crop}: Soil & Yellowing"]}

        if asks_pests:
            answer = (
                f"{crop} ಎಲೆಗಳ ಕೆಳಭಾಗದಲ್ಲಿ ಕೀಟ, ಬಿಳಿ ನೊಣ ಅಥವಾ ಜೇಡ ನುಸಿಗಳಿವೆಯೇ ಎಂದು ಪರಿಶೀಲಿಸಿ. ಸೌಮ್ಯ ಕೀಟಗಳಿಗೆ ಬೇವಿನ ಎಣ್ಣೆ (Neem-based care) ಅಥವಾ ನೀರಿನ ಸ್ಪ್ರೇ ಬಗ್ಗೆ ಲೇಬಲ್ ಸೂಚನೆ ಓದಿ ಬಳಸಿ."
                if is_kn
                else f"Inspect the underside of {crop} leaves with good light for aphids, whiteflies, or spider mites. Remove heavily curled tips manually and confirm any gentle soap/neem label instructions locally."
            )
            return {"answer": answer, "used_scan_context": True, "provider": "agroguide-local", "matched_records": [f"{crop}: Pests"]}

        if scan_result.get("status_tone") == "healthy":
            answer = (
                f"ನಿಮ್ಮ ಪ್ರಸ್ತುತ AgroScan AI ಸ್ಕ್ಯಾನ್ ({crop}) ಯಾವುದೇ ಸ್ಪಷ್ಟ ರೋಗ ಲಕ್ಷಣಗಳನ್ನು ತೋರಿಸಿಲ್ಲ{conf_str}. "
                "ಬೆಳಿಗ್ಗೆ ಸಮಯದಲ್ಲಿ ಎಲೆಗಳನ್ನು ಒದ್ದೆ ಮಾಡದೆ ಮಣ್ಣಿನ ಬುಡಕ್ಕೆ ನೀರು ಹಾಕಿ, ಗಿಡಗಳ ನಡುವೆ ಗಾಳಿಯಾಡುವಂತೆ ನೋಡಿ ಮತ್ತು ವಾರಕ್ಕೆ ಎರಡು ಬಾರಿ ಎಲೆಗಳ ಕೆಳಭಾಗವನ್ನು ಪರಿಶೀಲಿಸಿ."
                if is_kn
                else f"Your latest AgroScan AI check for {crop} showed no obvious disease signs{conf_str}. "
                "Keep watering at the soil line in the morning, maintain airy plant spacing, and inspect lower leaves twice a week."
            )
            return {
                "answer": answer,
                "used_scan_context": True,
                "provider": "agroguide-local",
                "matched_records": [f"{crop}: Healthy"],
            }

        if asks_safety:
            people_note = safety.get("people", "")
            pollinator_note = safety.get("pollinators", "")
            edible_note = safety.get("edible_crops", "")
            product_line = products[0]["category"] if products else ""
            if is_kn:
                answer = (
                    f"{disease}{conf_str} ಗಾಗಿ ಸುರಕ್ಷತಾ ಸಲಹೆ: {people_note} {pollinator_note} {edible_note} "
                    + (
                        f"ನೀವು {product_line} ಪರಿಗಣಿಸಿದರೆ, ಉತ್ಪನ್ನದ ಲೇಬಲ್‌ನಲ್ಲಿ ತಿಳಿಸಿರುವ ಪ್ರಮಾಣ ಮತ್ತು ಸ್ಥಳೀಯ ಕೃಷಿ ನಿಯಮಗಳನ್ನು ಮಾತ್ರ ಅನುಸರಿಸಿ."
                        if product_line
                        else ""
                    )
                ).strip()
            else:
                answer = (
                    f"Safety reminder for this possible {disease}{conf_str}: {people_note} {pollinator_note} {edible_note} "
                    + (
                        f"If considering {product_line}, always follow the exact product label and local regulations—never guess dosages."
                        if product_line
                        else ""
                    )
                ).strip()
        elif asks_prevention:
            prev_text = " ".join(prevention[:2])
            if is_kn:
                answer = (
                    f"{disease}{conf_str} ಮರುಕಳಿಸುವುದನ್ನು ತಡೆಯಲು: {prev_text} "
                    "ಎಲೆಗಳು ಒದ್ದೆಯಾಗಿರುವಾಗ ಕತ್ತರಿಸುವುದನ್ನು ತಪ್ಪಿಸಿ ಮತ್ತು ಬಿದ್ದ ಎಲೆಗಳನ್ನು ಸ್ವಚ್ಛಗೊಳಿಸಿ."
                )
            else:
                answer = (
                    f"To help prevent {disease}{conf_str} from spreading or returning: {prev_text} "
                    "Avoid pruning wet foliage and clear fallen debris around the base."
                )
        elif asks_treatment:
            steps_text = " ".join(immediate[:2])
            product_hint = (
                f" ಲಕ್ಷಣಗಳು ಮುಂದುವರಿದರೆ {products[0]['category']} ಕುರಿತು ಲೇಬಲ್ ನೋಡಿ ಪರಿಶೀಲಿಸಬಹುದು."
                if is_kn and products
                else f" If symptoms keep spreading after physical care, gardeners check labeled options such as {products[0]['category']}."
                if products
                else ""
            )
            if is_kn:
                answer = (
                    f"ಈ ಸಂಭಾವ್ಯ {disease}{conf_str} ಫಲಿತಾಂಶಕ್ಕೆ ಸುರಕ್ಷಿತ ಆರೈಕೆ ಹೆಜ್ಜೆಗಳು: {steps_text}{product_hint} "
                    "ಗಂಭೀರ ಹರಡುವಿಕೆ ಕಂಡರೆ ಸ್ಥಳೀಯ ಕೃಷಿ ವಿಸ್ತರಣಾ ಕೇಂದ್ರ ಅಥವಾ ರೈತ ಸಂಪರ್ಕ ಕೇಂದ್ರವನ್ನು ಸಂಪರ್ಕಿಸಿ."
                )
            else:
                answer = (
                    f"For this possible {disease}{conf_str} match on {crop}, start with low-risk care: {steps_text}{product_hint} "
                    "Consult your local agricultural extension office if symptoms spread rapidly."
                )
        else:
            steps_text = " ".join(immediate[:1])
            prev_text = " ".join(prevention[:1])
            if is_kn:
                answer = (
                    f"ನಿಮ್ಮ AgroScan AI ಫಲಿತಾಂಶವು {crop} ಮೇಲೆ ಸಂಭಾವ್ಯ {disease}{conf_str} ಲಕ್ಷಣಗಳನ್ನು ತೋರಿಸಿದೆ (ಇದು ದೃಶ್ಯ ಅಂದಾಜು ಮಾತ್ರ, ಪ್ರಯೋಗಾಲಯ ದೃಢೀಕರಣವಲ್ಲ). "
                    f"ಮೊದಲ ಕ್ರಮ: {steps_text} ತಡೆಗಟ್ಟುವಿಕೆ: {prev_text}"
                )
            else:
                answer = (
                    f"Your AgroScan AI scan indicates a possible {disease}{conf_str} match on {crop} (this is a visual screening estimate, not a lab confirmation). "
                    f"First step: {steps_text} Prevention: {prev_text}"
                )

        return {
            "answer": answer,
            "used_scan_context": True,
            "provider": "agroguide-local",
            "matched_records": [f"{crop}: {disease}"],
        }

    # Topic advice even before scanning any plant photo
    if topic_matches:
        top = topic_matches[0]
        if is_kn:
            answer = (
                f"Kaggle ಬೆಳೆ-ರೋಗ ಉಲ್ಲೇಖದಿಂದ **{format_crop_kn(top['crop_type'])} — {format_disease_kn(top['disease_name'])}** ({top['disease_category']}) ಮಾಹಿತಿ: "
                f"ಗಮನಿಸಬೇಕಾದ ಲಕ್ಷಣಗಳು: {top['symptoms']}. "
                f"ಕಡಿಮೆ-ಅಪಾಯದ ಆರೈಕೆ: {top['biological_control']}. ತಡೆಗಟ್ಟುವಿಕೆ: {top['prevention_method']}. "
                "ನಿಮ್ಮ ಸಸ್ಯದ ಎಲೆ ಫೋಟೋವನ್ನು AgroScan AI ವಿಭಾಗದಲ್ಲಿ ಸ್ಕ್ಯಾನ್ ಮಾಡಿದರೆ ಇನ್ನೂ ನಿಖರ ಮಾರ್ಗದರ್ಶನ ಸಿಗುತ್ತದೆ."
            )
        else:
            answer = (
                f"From the synced crop-care reference for **{top['crop_type']} — {top['disease_name']}** ({top['disease_category']}): "
                f"visible signs include {top['symptoms']}. "
                f"Low-risk care starts with {top['biological_control']}, and prevention focuses on {top['prevention_method']}. "
                "Scan a leaf photo in Plant Scanner for screening tailored to your specific plant."
            )
        return {
            "answer": answer,
            "used_scan_context": False,
            "provider": "agroguide-local",
            "matched_records": [f"{m['crop_type']}: {m['disease_name']}" for m in topic_matches],
        }

    if asks_water:
        return {
            "answer": (
                "ಸಾಮಾನ್ಯ ನೀರಾವರಿ ಸಲಹೆ: ಬೆಳಿಗ್ಗೆ ಸಮಯದಲ್ಲಿ ಎಲೆಗಳಿಗೆ ಅಲ್ಲದೆ ಮಣ್ಣಿನ ಬುಡಕ್ಕೆ ನೀರು ಹಾಕಿ. ಮಣ್ಣು 2 ಇಂಚು ಆಳದಲ್ಲಿ ಒಣಗಿದಾಗ ಮಾತ್ರ ನೀರು ಕೊಡಿ."
                if is_kn
                else "General watering tip: water directly at the root soil line in the morning so leaves stay dry, ensure pots/beds drain well, and water only when the top 1–2 inches of soil feel dry."
            ),
            "used_scan_context": False,
            "provider": "agroguide-local",
            "matched_records": ["General: Watering"],
        }

    if asks_yellow_soil:
        return {
            "answer": (
                "ಎಲೆಗಳು ಹಳದಿಯಾಗಲು ಹೆಚ್ಚುವರಿ ನೀರು, ಮಣ್ಣಿನ ಪೋಷಕಾಂಶ ಕೊರತೆ (ಸಾರಜನಕ) ಅಥವಾ ಬಿಸಿಲಿನ ಒತ್ತಡ ಕಾರಣವಾಗಬಹುದು. ಬುಡದ ಬಸಿ ಪರಿಶೀಲಿಸಿ, ಕಾಂಪೋಸ್ಟ್ ಸೇರಿಸಿ ಮತ್ತು ಎಲೆಯ ಫೋಟೋವನ್ನು Plant Scanner ನಲ್ಲಿ ಪರೀಕ್ಷಿಸಿ."
                if is_kn
                else "Leaf yellowing can come from overwatering, poor root drainage, low nitrogen/nutrients, or age on lower leaves. Check soil drainage, refresh organic compost, and upload a leaf photo in Plant Scanner to check for spots."
            ),
            "used_scan_context": False,
            "provider": "agroguide-local",
            "matched_records": ["General: Yellowing & Soil"],
        }

    if asks_pests:
        return {
            "answer": (
                "ಕೀಟ/ಹುಳು ಲಕ್ಷಣಗಳಿದ್ದರೆ ಎಲೆಯ ಕೆಳಭಾಗವನ್ನು ಪರಿಶೀಲಿಸಿ, ಹಾನಿಗೊಳಗಾದ ಕೊಂಬೆಗಳನ್ನು ತೆಗೆದುಹಾಕಿ ಮತ್ತು ಸ್ಥಳೀಯ ಕೃಷಿ ತಜ್ಞರ ಸಲಹೆಯಂತೆ ಸುರಕ್ಷಿತ ಕ್ರಮ ಅನುಸರಿಸಿ."
                if is_kn
                else "Check under leaves for aphids, whiteflies, or mites; wash hardy foliage gently or prune infested tips cleanly, and follow local label guidance for low-risk horticultural care."
            ),
            "used_scan_context": False,
            "provider": "agroguide-local",
            "matched_records": ["General: Pests"],
        }

    # Unclear image warning if latest scan failed quality check and question wasn't crop/topic-specific
    if scan_result and not scan_result.get("is_clear_image"):
        reason = scan_result.get("image_quality_note", "")
        answer = (
            f"ನಿಮ್ಮ ಹಿಂದಿನ ಫೋಟೋ ಸ್ಪಷ್ಟವಾಗಿಲ್ಲದ ಕಾರಣ ರೋಗವನ್ನು ನಿರ್ಧರಿಸಲು ಸಾಧ್ಯವಾಗಲಿಲ್ಲ ({reason}). "
            "ದಯವಿಟ್ಟು ಸಹಜ ಹಗಲು ಬೆಳಕಿನಲ್ಲಿ 1–2 ಎಲೆಗಳ ಹತ್ತಿರದ ಫೋಟೋವನ್ನು ಮತ್ತೆ ಸ್ಕ್ಯಾನ್ ಮಾಡಿ."
            if is_kn
            else f"The previous photo was unclear ({reason}), so no disease was confirmed. "
            "Please upload a bright, close-up photo of 1–2 leaves in natural daylight and scan again."
        )
        return {
            "answer": answer,
            "used_scan_context": False,
            "provider": "agroguide-local",
            "matched_records": [],
        }

    answer = (
        "ನಾನು ಇನ್ನೂ ಎಲೆಯ ಫೋಟೋವನ್ನು ಸ್ಕ್ಯಾನ್ ಮಾಡಿಲ್ಲ. Plant Scanner ನಲ್ಲಿ ಎಲೆಯ ಫೋಟೋ ಸ್ಕ್ಯಾನ್ ಮಾಡಿ ಅಥವಾ ಯಾವುದೇ ಬೆಳೆ, ರೋಗ, ನೀರು, ಗೊಬ್ಬರ ಅಥವಾ ಕೀಟದ ಬಗ್ಗೆ ಕೇಳಿ (ಉದಾ: ಟೊಮೇಟೊ ಅರ್ಲಿ ಬ್ಲೈಟ್, ಬೂದಿ ರೋಗ, ಎಲೆ ಹಳದಿ)."
        if is_kn
        else "I have not scanned a plant photo yet. Upload a leaf photo in Plant Scanner, or ask about any crop, symptom, watering, soil, or pest (for example: Tomato early blight, powdery mildew, yellowing leaves)."
    )
    return {
        "answer": answer,
        "used_scan_context": False,
        "provider": "agroguide-local",
        "matched_records": [],
    }
