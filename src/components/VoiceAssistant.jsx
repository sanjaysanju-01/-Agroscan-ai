import { useCallback, useEffect, useId, useRef, useState } from 'react';
import {
  AlertCircle,
  Loader2,
  MessageSquare,
  Mic,
  MicOff,
  Pause,
  Play,
  RefreshCw,
  RotateCcw,
  Send,
  Sprout,
  Square,
  Volume2,
  VolumeX,
} from 'lucide-react';
import { useLanguage } from '../i18n/LanguageContext';
import { TRANSLATIONS } from '../i18n/translations';
import { askPlantCareAssistant } from '../utils/apiClient';
import {
  getFriendlySpeechError,
  getSpeechLocale,
  getSpeechRecognitionConstructor,
  hasSpeechSynthesisVoiceForLanguage,
  isSpeechRecognitionSupported,
  isSpeechSynthesisSupported,
} from '../utils/voiceSupport';
import './VoiceAssistant.css';

export default function VoiceAssistant({ scanResult, assistantRef }) {
  const { language } = useLanguage();
  const t = TRANSLATIONS[language].assistant;

  const [questionText, setQuestionText] = useState('');
  const [interimText, setInterimText] = useState('');
  const [isListening, setIsListening] = useState(false);
  const [micError, setMicError] = useState('');
  const [apiError, setApiError] = useState('');
  const [lastFailedQuestion, setLastFailedQuestion] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [messages, setMessages] = useState([]);
  const [autoSpeak, setAutoSpeak] = useState(true);
  const [ttsStatus, setTtsStatus] = useState('idle');
  const [speakingMessageId, setSpeakingMessageId] = useState(null);
  const [hasTtsVoiceForLang, setHasTtsVoiceForLang] = useState(true);

  const speechInputSupported = isSpeechRecognitionSupported();
  const ttsSupported = isSpeechSynthesisSupported();

  const recognitionRef = useRef(null);
  const baseTextRef = useRef('');
  const textareaRef = useRef(null);
  const headingId = useId();
  const inputId = useId();

  const stopSpeechOutput = useCallback(() => {
    if (typeof window !== 'undefined' && 'speechSynthesis' in window) {
      window.speechSynthesis.cancel();
    }
    setTtsStatus('idle');
    setSpeakingMessageId(null);
  }, []);

  const stopListening = useCallback(() => {
    if (recognitionRef.current) {
      try {
        recognitionRef.current.stop();
      } catch {
        // Ignore already-stopped recognition
      }
    }
    setIsListening(false);
    setInterimText('');
  }, []);

  // Refresh TTS voice availability when language switches or browser voices load
  useEffect(() => {
    if (!ttsSupported) {
      setHasTtsVoiceForLang(false);
      return;
    }

    const updateVoiceCheck = () => {
      setHasTtsVoiceForLang(hasSpeechSynthesisVoiceForLanguage(language));
    };

    updateVoiceCheck();
    const synth = window.speechSynthesis;
    if (synth && typeof synth.addEventListener === 'function') {
      synth.addEventListener('voiceschanged', updateVoiceCheck);
      return () => synth.removeEventListener('voiceschanged', updateVoiceCheck);
    }
    return undefined;
  }, [language, ttsSupported]);

  // Cancel active speech/listening when language changes so locale stays in sync
  useEffect(() => {
    stopSpeechOutput();
    if (isListening) {
      stopListening();
    }
    setMicError('');
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [language]);

  useEffect(() => {
    return () => {
      if (recognitionRef.current) {
        try {
          recognitionRef.current.abort();
        } catch {
          // Ignore cleanup errors
        }
      }
      stopSpeechOutput();
    };
  }, [stopSpeechOutput]);

  const speakText = useCallback(
    (text, messageId) => {
      if (!ttsSupported || !text) return;

      const synth = window.speechSynthesis;
      synth.cancel();

      const locale = getSpeechLocale(language);
      const langPrefix = language === 'kn' ? 'kn' : 'en';

      const utterance = new SpeechSynthesisUtterance(text);
      utterance.lang = locale;
      utterance.rate = 1;
      utterance.pitch = 1;

      const voices = synth.getVoices ? synth.getVoices() : [];
      const matchingVoice =
        voices.find((v) => v.lang && v.lang.toLowerCase().startsWith(langPrefix) && v.localService) ||
        voices.find((v) => v.lang && v.lang.toLowerCase().startsWith(langPrefix));
      if (matchingVoice) {
        utterance.voice = matchingVoice;
      }

      utterance.onstart = () => {
        setTtsStatus('speaking');
        setSpeakingMessageId(messageId);
      };
      utterance.onpause = () => {
        setTtsStatus('paused');
      };
      utterance.onresume = () => {
        setTtsStatus('speaking');
      };
      utterance.onend = () => {
        setTtsStatus('idle');
        setSpeakingMessageId(null);
      };
      utterance.onerror = () => {
        setTtsStatus('idle');
        setSpeakingMessageId(null);
      };

      setTtsStatus('speaking');
      setSpeakingMessageId(messageId);
      synth.speak(utterance);
    },
    [language, ttsSupported]
  );

  const handlePauseOrResumeTts = () => {
    if (!ttsSupported) return;
    const synth = window.speechSynthesis;
    if (ttsStatus === 'speaking') {
      synth.pause();
      setTtsStatus('paused');
    } else if (ttsStatus === 'paused') {
      synth.resume();
      setTtsStatus('speaking');
    }
  };

  const handleToggleMicrophone = () => {
    setMicError('');

    if (!speechInputSupported) {
      setMicError(t.speechUnsupported);
      textareaRef.current?.focus();
      return;
    }

    if (isListening) {
      stopListening();
      return;
    }

    stopSpeechOutput();

    const SpeechRecognitionCtor = getSpeechRecognitionConstructor();
    if (!SpeechRecognitionCtor) return;

    const recognition = new SpeechRecognitionCtor();
    recognition.lang = getSpeechLocale(language);
    recognition.interimResults = true;
    recognition.continuous = false;
    recognition.maxAlternatives = 1;

    baseTextRef.current = questionText.trim();
    let finalTranscript = '';

    recognition.onstart = () => {
      setIsListening(true);
      setInterimText('');
      setMicError('');
    };

    recognition.onresult = (event) => {
      let interim = '';
      let finalized = '';
      for (let i = event.resultIndex; i < event.results.length; i += 1) {
        const transcript = event.results[i][0]?.transcript || '';
        if (event.results[i].isFinal) {
          finalized += transcript;
        } else {
          interim += transcript;
        }
      }

      if (finalized) {
        finalTranscript = `${finalTranscript} ${finalized}`.trim();
        const combined = [baseTextRef.current, finalTranscript].filter(Boolean).join(' ').trim();
        setQuestionText(combined);
      }
      setInterimText(interim.trim());
    };

    recognition.onerror = (event) => {
      setIsListening(false);
      setInterimText('');
      setMicError(getFriendlySpeechError(event.error, language));
    };

    recognition.onend = () => {
      setIsListening(false);
      setInterimText('');
      recognitionRef.current = null;
      textareaRef.current?.focus();
    };

    recognitionRef.current = recognition;

    try {
      recognition.start();
    } catch {
      setIsListening(false);
      setMicError(t.micStartFailed);
    }
  };

  const submitQuestion = async (rawQuestion) => {
    const trimmed = String(rawQuestion || '').trim();
    if (!trimmed || isLoading) return;

    if (isListening) {
      stopListening();
    }
    stopSpeechOutput();

    setApiError('');
    setLastFailedQuestion('');
    setIsLoading(true);

    const userMsgId = `user-${Date.now()}`;
    const userMsg = { id: userMsgId, role: 'user', text: trimmed };
    const nextHistory = [...messages, userMsg];
    setMessages(nextHistory);
    setQuestionText('');
    setInterimText('');

    try {
      const reply = await askPlantCareAssistant({
        question: trimmed,
        history: nextHistory.slice(-6).map((m) => ({ role: m.role, text: m.text })),
        scanContext: scanResult || null,
        language,
      });

      const assistantMsgId = `assistant-${Date.now()}`;
      const assistantMsg = {
        id: assistantMsgId,
        role: 'assistant',
        text: reply.answer,
        usedScanContext: Boolean(reply.usedScanContext),
        provider: reply.provider || '',
      };

      setMessages((prev) => [...prev, assistantMsg]);

      if (autoSpeak && ttsSupported && hasTtsVoiceForLang) {
        speakText(reply.answer, assistantMsgId);
      }
    } catch (error) {
      setApiError(error?.message || t.micStartFailed);
      setLastFailedQuestion(trimmed);
      setQuestionText(trimmed);
    } finally {
      setIsLoading(false);
    }
  };

  const handleFormSubmit = (event) => {
    event.preventDefault();
    submitQuestion(questionText);
  };

  const handleTextareaKeyDown = (event) => {
    if (event.key === 'Enter' && !event.shiftKey) {
      event.preventDefault();
      submitQuestion(questionText);
    }
  };

  const handlePromptChipClick = (promptText) => {
    setQuestionText(promptText);
    submitQuestion(promptText);
  };

  const latestAssistantMsg = [...messages].reverse().find((m) => m.role === 'assistant');
  const displayDraftValue =
    isListening && interimText
      ? [questionText.trim(), interimText].filter(Boolean).join(' ')
      : questionText;
  const quickPrompts = scanResult ? t.scanPrompts : t.generalPrompts;

  return (
    <section
      id="voice-assistant"
      ref={assistantRef}
      tabIndex={-1}
      className="section assistant-section"
      aria-labelledby={headingId}
    >
      <div className="container">
        <div className="assistant-shell">
          <div className="assistant-header">
            <div>
              <span className="section-eyebrow">
                <span className="eyebrow-dot" aria-hidden="true" />
                {t.eyebrow}
              </span>
              <h2 id={headingId} className="section-title">
                {t.title}
              </h2>
              <p className="section-subtitle">{t.subtitle}</p>
            </div>

            <div className="assistant-header-controls">
              <div
                className={`context-status-pill ${scanResult ? 'has-scan' : 'no-scan'}`}
                role="status"
              >
                <Sprout size={16} aria-hidden="true" />
                <span>
                  {scanResult
                    ? t.contextScan(scanResult.plantName, scanResult.possibleDisease)
                    : t.contextNone}
                </span>
              </div>

              {ttsSupported && (
                <button
                  type="button"
                  className={`btn btn-secondary auto-speak-btn ${autoSpeak ? 'is-on' : ''}`}
                  aria-pressed={autoSpeak}
                  onClick={() => {
                    if (autoSpeak) stopSpeechOutput();
                    setAutoSpeak((prev) => !prev);
                  }}
                >
                  {autoSpeak ? (
                    <Volume2 size={17} aria-hidden="true" />
                  ) : (
                    <VolumeX size={17} aria-hidden="true" />
                  )}
                  {autoSpeak ? t.autoSpeakOn : t.autoSpeakOff}
                </button>
              )}
            </div>
          </div>

          {!speechInputSupported && (
            <div className="voice-info-banner" role="note">
              <MicOff size={18} aria-hidden="true" />
              <p>{t.speechUnsupported}</p>
            </div>
          )}

          {ttsSupported && language === 'kn' && !hasTtsVoiceForLang && (
            <div className="voice-info-banner" role="note">
              <VolumeX size={18} aria-hidden="true" />
              <p>{t.ttsLangUnavailable}</p>
            </div>
          )}

          <form className="assistant-composer" onSubmit={handleFormSubmit}>
            <div className="voice-trigger-row">
              <button
                type="button"
                className={`btn talk-btn ${isListening ? 'is-listening' : 'btn-primary'}`}
                onClick={handleToggleMicrophone}
                aria-pressed={isListening}
                aria-disabled={!speechInputSupported}
                disabled={isLoading}
              >
                {isListening ? (
                  <>
                    <Square size={18} aria-hidden="true" />
                    {t.stopListeningBtn}
                  </>
                ) : (
                  <>
                    <Mic size={19} aria-hidden="true" />
                    {t.talkBtn}
                  </>
                )}
              </button>

              <div className="listening-status-text" role="status" aria-live="polite">
                {isListening
                  ? t.listeningStatus
                  : speechInputSupported
                    ? t.idleSupported
                    : t.idleTypedOnly}
              </div>
            </div>

            {micError && (
              <div className="voice-alert-banner" role="alert">
                <AlertCircle size={18} aria-hidden="true" />
                <span>{micError}</span>
              </div>
            )}

            <div className="transcript-box">
              <label htmlFor={inputId} className="transcript-label">
                {t.reviewLabel}
              </label>
              <textarea
                id={inputId}
                ref={textareaRef}
                rows={3}
                className="transcript-textarea"
                placeholder={scanResult ? t.placeholderScan : t.placeholderGeneral}
                value={displayDraftValue}
                onChange={(e) => {
                  if (isListening) stopListening();
                  setQuestionText(e.target.value);
                }}
                onKeyDown={handleTextareaKeyDown}
                disabled={isLoading}
              />

              <div className="composer-actions">
                <span className="composer-hint">{t.editHint}</span>
                <div className="composer-buttons">
                  {questionText.trim() && (
                    <button
                      type="button"
                      className="btn btn-ghost"
                      onClick={() => {
                        setQuestionText('');
                        setInterimText('');
                      }}
                      disabled={isLoading}
                    >
                      {t.clearBtn}
                    </button>
                  )}
                  <button
                    type="submit"
                    className="btn btn-primary submit-question-btn"
                    disabled={isLoading || !displayDraftValue.trim()}
                  >
                    {isLoading ? (
                      <>
                        <Loader2 size={17} className="spin-icon" aria-hidden="true" />
                        {t.thinkingBtn}
                      </>
                    ) : (
                      <>
                        <Send size={17} aria-hidden="true" />
                        {t.askBtn}
                      </>
                    )}
                  </button>
                </div>
              </div>
            </div>

            <div className="quick-prompts-row">
              <span className="quick-prompts-label">{t.tryAsking}</span>
              <div className="quick-prompts-list" role="group" aria-label={t.tryAsking}>
                {quickPrompts.map((prompt) => (
                  <button
                    key={prompt}
                    type="button"
                    className="prompt-chip"
                    onClick={() => handlePromptChipClick(prompt)}
                    disabled={isLoading}
                  >
                    {prompt}
                  </button>
                ))}
              </div>
            </div>
          </form>

          {isLoading && (
            <div className="assistant-loading" role="status" aria-live="polite">
              <Loader2 size={19} className="spin-icon" aria-hidden="true" />
              <span>{t.loadingText}</span>
            </div>
          )}

          {apiError && (
            <div className="assistant-error-card" role="alert">
              <div className="assistant-error-main">
                <AlertCircle size={19} aria-hidden="true" />
                <span>{apiError}</span>
              </div>
              {lastFailedQuestion && (
                <button
                  type="button"
                  className="btn btn-secondary"
                  onClick={() => submitQuestion(lastFailedQuestion)}
                  disabled={isLoading}
                >
                  <RefreshCw size={16} aria-hidden="true" />
                  {t.retryBtn}
                </button>
              )}
            </div>
          )}

          {latestAssistantMsg && ttsSupported && (
            <div className="tts-player-bar" role="region" aria-label={t.ttsReady}>
              <div className="tts-player-status" role="status" aria-live="polite">
                <Volume2 size={18} aria-hidden="true" />
                <span>
                  {ttsStatus === 'speaking'
                    ? t.ttsSpeaking
                    : ttsStatus === 'paused'
                      ? t.ttsPaused
                      : t.ttsReady}
                </span>
              </div>

              <div className="tts-player-buttons">
                <button
                  type="button"
                  className="btn btn-secondary tts-btn"
                  onClick={() => speakText(latestAssistantMsg.text, latestAssistantMsg.id)}
                >
                  <RotateCcw size={16} aria-hidden="true" />
                  {t.replayBtn}
                </button>

                <button
                  type="button"
                  className="btn btn-secondary tts-btn"
                  onClick={handlePauseOrResumeTts}
                  disabled={ttsStatus === 'idle'}
                >
                  {ttsStatus === 'paused' ? (
                    <>
                      <Play size={16} aria-hidden="true" />
                      {t.resumeBtn}
                    </>
                  ) : (
                    <>
                      <Pause size={16} aria-hidden="true" />
                      {t.pauseBtn}
                    </>
                  )}
                </button>

                <button
                  type="button"
                  className="btn btn-secondary tts-btn"
                  onClick={stopSpeechOutput}
                  disabled={ttsStatus === 'idle'}
                >
                  <Square size={15} aria-hidden="true" />
                  {t.stopTtsBtn}
                </button>
              </div>
            </div>
          )}

          {messages.length > 0 && (
            <div className="assistant-thread" aria-label={t.eyebrow} aria-live="polite">
              {messages.map((msg) => {
                const isThisSpeaking = speakingMessageId === msg.id && ttsStatus !== 'idle';
                return (
                  <article
                    key={msg.id}
                    className={`thread-bubble ${msg.role === 'user' ? 'is-user' : 'is-assistant'}`}
                  >
                    <div className="thread-meta">
                      <span className="thread-author">
                        <MessageSquare size={14} aria-hidden="true" />
                        {msg.role === 'user' ? t.youLabel : t.botLabel}
                      </span>

                      {msg.role === 'assistant' && ttsSupported && (
                        <button
                          type="button"
                          className="bubble-replay-btn"
                          onClick={() => speakText(msg.text, msg.id)}
                          aria-label={t.listenBtn}
                        >
                          <Volume2 size={14} aria-hidden="true" />
                          {isThisSpeaking ? t.speakingBtn : t.listenBtn}
                        </button>
                      )}
                    </div>
                    <p className="thread-text">{msg.text}</p>
                  </article>
                );
              })}
            </div>
          )}
        </div>
      </div>
    </section>
  );
}
