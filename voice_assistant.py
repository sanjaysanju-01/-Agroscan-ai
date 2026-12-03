"""
Voice Assistant module for AgroScan AI (Kannada kn-IN & English en-US).
Provides browser Web Speech API microphone speech-to-text, spoken text-to-speech playback,
and native Streamlit microphone capture wired directly into AgroGuide AI.
"""

from __future__ import annotations

import html
import json
import streamlit as st
import streamlit.components.v1 as components

from agroguide import ask_agroguide


def get_speech_locale(language: str) -> str:
    return "kn-IN" if language == "kn" else "en-US"


def build_voice_widget_html(language: str = "kn", latest_answer: str = "") -> str:
    is_kn = language == "kn"
    locale = get_speech_locale(language)
    safe_answer = json.dumps(str(latest_answer or ""))
    safe_locale = json.dumps(locale)

    mic_label = "ಮೈಕ್ರೊಫೋನ್ ಪ್ರಾರಂಭಿಸಿ (ಕನ್ನಡ ಧ್ವನಿ)" if is_kn else "Start Microphone (Speak)"
    stop_label = "ನಿಲ್ಲಿಸಿ" if is_kn else "Stop Mic"
    speak_label = "ಉತ್ತರವನ್ನು ಕೇಳಿ (Voice Playback)" if is_kn else "Speak Latest Answer"
    stop_tts_label = "ಧ್ವನಿ ನಿಲ್ಲಿಸಿ" if is_kn else "Stop Voice"
    copy_label = "ಪಠ್ಯ ನಕಲಿಸಿ (Copy)" if is_kn else "Copy Transcript"
    status_ready = (
        "ಕನ್ನಡ (kn-IN) ಅಥವಾ ಇಂಗ್ಲಿಷ್‌ನಲ್ಲಿ ಮಾತನಾಡಲು ಕೆಳಗಿನ ಬಟನ್ ಒತ್ತಿರಿ."
        if is_kn
        else "Tap Start Microphone below and speak clearly, then paste into the question box."
    )
    placeholder = (
        "ನಿಮ್ಮ ಧ್ವನಿ ಪಠ್ಯ ಇಲ್ಲಿ ಕಾಣಿಸುತ್ತದೆ..."
        if is_kn
        else "Recognized speech transcript will appear here..."
    )

    return f"""<!doctype html>
<html>
<head>
<meta charset="utf-8" />
<style>
  body {{
    margin: 0;
    font-family: 'Segoe UI', system-ui, -apple-system, sans-serif;
    background: transparent;
    color: #0f291a;
  }}
  .voice-card {{
    background: #ffffff;
    border: 1.5px solid #bbf7d0;
    border-radius: 18px;
    padding: 16px 18px;
    box-shadow: 0 8px 22px rgba(20, 83, 45, 0.08);
  }}
  .btn-row {{
    display: flex;
    flex-wrap: wrap;
    gap: 10px;
    margin-bottom: 12px;
  }}
  button {{
    border: 0;
    border-radius: 999px;
    padding: 10px 18px;
    font-weight: 700;
    font-size: 14px;
    cursor: pointer;
    transition: transform 150ms ease, opacity 150ms ease;
  }}
  button:hover {{
    transform: translateY(-1px);
  }}
  .btn-primary {{
    background: linear-gradient(135deg, #14532d, #16a34a);
    color: #ffffff;
  }}
  .btn-primary.listening {{
    background: linear-gradient(135deg, #b45309, #d97706);
  }}
  .btn-secondary {{
    background: #ecfdf5;
    color: #14532d;
    border: 1.5px solid #86efac;
  }}
  .status {{
    font-size: 13px;
    font-weight: 600;
    color: #166534;
    margin-bottom: 10px;
  }}
  textarea {{
    width: 100%;
    box-sizing: border-box;
    min-height: 74px;
    border-radius: 12px;
    border: 1.5px solid #bbf7d0;
    background: #f6fbf7;
    padding: 10px 12px;
    font-size: 14px;
    color: #0f291a;
    resize: vertical;
  }}
</style>
</head>
<body>
  <div class="voice-card">
    <div class="btn-row">
      <button id="micBtn" class="btn-primary" type="button">{html.escape(mic_label)}</button>
      <button id="copyBtn" class="btn-secondary" type="button">{html.escape(copy_label)}</button>
      <button id="speakBtn" class="btn-secondary" type="button">{html.escape(speak_label)}</button>
      <button id="stopTtsBtn" class="btn-secondary" type="button">{html.escape(stop_tts_label)}</button>
    </div>
    <div id="statusText" class="status">{html.escape(status_ready)}</div>
    <textarea id="transcriptBox" placeholder="{html.escape(placeholder)}"></textarea>
  </div>

<script>
  const locale = {safe_locale};
  const latestAnswer = {safe_answer};
  const micLabel = {json.dumps(mic_label)};
  const stopLabel = {json.dumps(stop_label)};

  const micBtn = document.getElementById('micBtn');
  const copyBtn = document.getElementById('copyBtn');
  const speakBtn = document.getElementById('speakBtn');
  const stopTtsBtn = document.getElementById('stopTtsBtn');
  const statusEl = document.getElementById('statusText');
  const transcriptEl = document.getElementById('transcriptBox');

  const Rec = window.SpeechRecognition || window.webkitSpeechRecognition;
  let recognition = null;
  let isListening = false;

  if (!Rec) {{
    statusEl.textContent = locale === 'kn-IN'
      ? 'ಈ ಬ್ರೌಸರ್‌ನಲ್ಲಿ ನೇರ ಮೈಕ್ ಪಠ್ಯ ಬೆಂಬಲ ಲಭ್ಯವಿಲ್ಲ — ಕೆಳಗಿನ ಆಡಿಯೋ ರೆಕಾರ್ಡರ್ ಅಥವಾ ಪಠ್ಯ ಪೆಟ್ಟಿಗೆ ಬಳಸಿ.'
      : 'Browser SpeechRecognition is unavailable here — use the audio recorder or type box below.';
    micBtn.disabled = true;
    micBtn.style.opacity = '0.55';
  }}

  micBtn.addEventListener('click', () => {{
    if (!Rec) return;
    if (isListening && recognition) {{
      recognition.stop();
      return;
    }}
    recognition = new Rec();
    recognition.lang = locale;
    recognition.interimResults = true;
    recognition.continuous = false;

    recognition.onstart = () => {{
      isListening = true;
      micBtn.textContent = stopLabel;
      micBtn.classList.add('listening');
      statusEl.textContent = locale === 'kn-IN'
        ? 'ಕೇಳುತ್ತಿದೆ... ದಯವಿಟ್ಟು ಸ್ಪಷ್ಟವಾಗಿ ಮಾತನಾಡಿ.'
        : 'Listening... speak naturally into your microphone.';
    }};

    recognition.onresult = (event) => {{
      let finalStr = '';
      for (let i = 0; i < event.results.length; i++) {{
        finalStr += event.results[i][0].transcript + ' ';
      }}
      transcriptEl.value = finalStr.trim();
    }};

    recognition.onerror = (event) => {{
      statusEl.textContent = 'Microphone notice: ' + (event.error || 'access blocked');
    }};

    recognition.onend = () => {{
      isListening = false;
      micBtn.textContent = micLabel;
      micBtn.classList.remove('listening');
      statusEl.textContent = transcriptEl.value
        ? (locale === 'kn-IN' ? 'ಧ್ವನಿ ಗುರುತಿಸಲಾಗಿದೆ! ಕೆಳಗಿನ ಪೆಟ್ಟಿಗೆಯಲ್ಲಿ ನಕಲಿಸಿ/ಕಳುಹಿಸಿ.' : 'Speech captured! Copy it below to ask AgroGuide AI.')
        : {json.dumps(status_ready)};
    }};

    try {{
      recognition.start();
    }} catch (err) {{
      statusEl.textContent = 'Could not start microphone: ' + err.message;
    }}
  }});

  copyBtn.addEventListener('click', async () => {{
    if (!transcriptEl.value.trim()) return;
    try {{
      await navigator.clipboard.writeText(transcriptEl.value.trim());
      statusEl.textContent = locale === 'kn-IN' ? 'ಪಠ್ಯ ನಕಲಿಸಲಾಗಿದೆ!' : 'Copied transcript to clipboard!';
    }} catch {{
      transcriptEl.select();
      document.execCommand('copy');
      statusEl.textContent = locale === 'kn-IN' ? 'ಪಠ್ಯ ನಕಲಿಸಲಾಗಿದೆ!' : 'Copied transcript!';
    }}
  }});

  speakBtn.addEventListener('click', () => {{
    if (!('speechSynthesis' in window) || !latestAnswer) {{
      statusEl.textContent = locale === 'kn-IN'
        ? 'ಮೊದಲು AgroGuide AI ನಿಂದ ಉತ್ತರ ಪಡೆಯಿರಿ.'
        : 'Ask a question below first to hear the spoken answer.';
      return;
    }}
    window.speechSynthesis.cancel();
    const utter = new SpeechSynthesisUtterance(latestAnswer);
    utter.lang = locale;
    const voices = window.speechSynthesis.getVoices() || [];
    const match = voices.find((v) => (v.lang || '').toLowerCase().startsWith(locale.split('-')[0]));
    if (match) utter.voice = match;
    utter.rate = 0.96;
    window.speechSynthesis.speak(utter);
  }});

  stopTtsBtn.addEventListener('click', () => {{
    if ('speechSynthesis' in window) {{
      window.speechSynthesis.cancel();
    }}
  }});
</script>
</body>
</html>
"""


def render_voice_assistant(
    scan_result: dict | None = None,
    default_language: str = "kn",
) -> None:
    """Renders the bilingual Kannada & English voice assistant section in Streamlit."""
    lang_choice = st.radio(
        "Voice Language / ಧ್ವನಿ ಭಾಷೆ",
        options=["kn", "en"],
        index=0 if default_language == "kn" else 1,
        format_func=lambda code: "ಕನ್ನಡ (Kannada - kn-IN)" if code == "kn" else "English (en-US)",
        horizontal=True,
        key="voice_lang_select",
    )
    is_kn = lang_choice == "kn"

    latest_answer = ""
    voice_history = st.session_state.get("voice_chat_history", [])
    for msg in reversed(voice_history):
        if msg.get("role") == "assistant":
            latest_answer = msg.get("text", "")
            break

    st.markdown(
        (
            "ಕನ್ನಡ ಅಥವಾ ಇಂಗ್ಲಿಷ್‌ನಲ್ಲಿ ಮಾತನಾಡಿ ಪ್ರಶ್ನೆ ಕೇಳಿ ಮತ್ತು **AgroGuide AI** ಉತ್ತರವನ್ನು ಧ್ವನಿಯಲ್ಲಿ ಕೇಳಿ."
            if is_kn
            else "Speak in **Kannada** (`kn-IN`) or **English** (`en-US`) using your browser microphone and listen to **AgroGuide AI** read the care steps aloud."
        )
    )

    components.html(
        build_voice_widget_html(language=lang_choice, latest_answer=latest_answer),
        height=230,
    )

    # Native Streamlit audio recorder (available in Streamlit >= 1.40) for recording verification
    if hasattr(st, "audio_input"):
        recorded = st.audio_input(
            "ರೈತ ಧ್ವನಿ ರೆಕಾರ್ಡರ್ (ಅಥವಾ ಕೆಳಗೆ ಟೈಪ್ ಮಾಡಿ)"
            if is_kn
            else "Voice clip recorder (optional) or send recognized transcript below",
            key="voice_native_mic",
        )
        if recorded is not None:
            st.audio(recorded)
            st.caption(
                "ಧ್ವನಿ ಕ್ಲಿಪ್ ರೆಕಾರ್ಡ್ ಆಗಿದೆ. ದಯವಿಟ್ಟು ಮೇಲಿನ ಮೈಕ್ ಪಠ್ಯವನ್ನು ಕೆಳಗಿನ ಪ್ರಶ್ನೆ ಪೆಟ್ಟಿಗೆಯಲ್ಲಿ ನಮೂದಿಸಿ ಕಳುಹಿಸಿ."
                if is_kn
                else "Voice clip recorded. Paste your spoken question or tap a quick Kannada/English prompt below."
            )

    with st.form("voice_question_form", clear_on_submit=False):
        voice_q = st.text_input(
            "ಪ್ರಶ್ನೆಯನ್ನು ಪರಿಶೀಲಿಸಿ / ಕಳುಹಿಸಿ (ಕನ್ನಡ ಅಥವಾ ಇಂಗ್ಲಿಷ್)"
            if is_kn
            else "Review or type your voice question",
            placeholder=(
                "ಉದಾ: ನನ್ನ ಎಲೆಯ ರೋಗಕ್ಕೆ ಸುರಕ್ಷಿತ ಪರಿಹಾರವೇನು?"
                if is_kn
                else "e.g., How can I safely protect my crop from this disease?"
            ),
            key="voice_question_input",
        )
        submitted = st.form_submit_button(
            "AgroGuide AI ಗೆ ಕೇಳಿ" if is_kn else "Ask with Voice Context",
            type="primary",
        )

    quick_col1, quick_col2, quick_col3 = st.columns(3)
    quick_prompts = (
        [
            "ಈ ಎಲೆಗೆ ಯಾವ ರೋಗ ಬಂದಿರಬಹುದು?",
            "ಇದನ್ನು ಸುರಕ್ಷಿತವಾಗಿ ಹೇಗೆ ನಿಯಂತ್ರಿಸುವುದು?",
            "ಮುಂದೆ ರೋಗ ಬರದಂತೆ ತಡೆಯುವುದು ಹೇಗೆ?",
        ]
        if is_kn
        else [
            "What might be wrong with my leaf?",
            "How should I care for it safely?",
            "How do I prevent this next week?",
        ]
    )

    clicked_prompt = None
    if quick_col1.button(quick_prompts[0], key="vq_1", use_container_width=True):
        clicked_prompt = quick_prompts[0]
    if quick_col2.button(quick_prompts[1], key="vq_2", use_container_width=True):
        clicked_prompt = quick_prompts[1]
    if quick_col3.button(quick_prompts[2], key="vq_3", use_container_width=True):
        clicked_prompt = quick_prompts[2]

    final_question = clicked_prompt or (voice_q if submitted else "")
    if final_question.strip():
        reply = ask_agroguide(final_question, scan_result=scan_result, language=lang_choice)
        history = list(st.session_state.get("voice_chat_history", []))
        history.append({"role": "user", "text": final_question.strip()})
        history.append({"role": "assistant", "text": reply["answer"], "provider": reply["provider"]})
        st.session_state["voice_chat_history"] = history[-10:]
        st.rerun()

    if voice_history:
        st.markdown("#### " + ("ಧ್ವನಿ ಸಂಭಾಷಣೆ" if is_kn else "Voice Conversation"))
        for msg in voice_history[-4:]:
            if msg["role"] == "user":
                st.info(f"**{'ರೈತರು' if is_kn else 'Farmer'}:** {msg['text']}")
            else:
                st.success(f"**AgroGuide AI:** {msg['text']}")
