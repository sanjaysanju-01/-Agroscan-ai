import { useCallback, useEffect, useId, useRef, useState } from 'react';
import {
  AlertCircle,
  AlertTriangle,
  Camera,
  CheckCircle2,
  Droplets,
  Edit3,
  FlaskConical,
  ImagePlus,
  Info,
  Loader2,
  ScanLine,
  Sprout,
  Trash2,
  X,
} from 'lucide-react';
import { useLanguage } from '../i18n/LanguageContext';
import { TRANSLATIONS } from '../i18n/translations';
import { getFriendlyCameraError, isCameraApiSupported } from '../utils/cameraSupport';
import { validatePlantImageFile } from '../utils/fileValidation';
import {
  analyzeSoilPhotoInBrowser,
  evaluateSoilFertility,
  SOIL_TYPES,
} from '../utils/soilScanner';
import './SoilScannerPage.css';

export default function SoilScannerPage({
  initialCrop = '',
  onGoToPlantScanner,
  soilRef,
}) {
  const { language } = useLanguage();
  const t = TRANSLATIONS[language].soilScanner;

  const headingId = useId();
  const formRef = useRef(null);
  const fileInputRef = useRef(null);
  const videoRef = useRef(null);
  const streamRef = useRef(null);
  const objectUrlRef = useRef(null);

  const [inputs, setInputs] = useState({
    crop: initialCrop || '',
    location: '',
    measurementSource: 'user-entered',
    ph: '',
    moisture: '',
    temperature: '',
    soilType: 'unknown',
    npkUnit: 'kg/ha',
    nitrogen: '',
    phosphorus: '',
    potassium: '',
  });

  const [soilPhoto, setSoilPhoto] = useState(null);
  const [cameraState, setCameraState] = useState('idle');
  const [cameraError, setCameraError] = useState('');
  const [isChecking, setIsChecking] = useState(false);
  const [validationErrors, setValidationErrors] = useState({});
  const [photoError, setPhotoError] = useState('');
  const [report, setReport] = useState(null);

  useEffect(() => {
    if (initialCrop) {
      setInputs((prev) => ({ ...prev, crop: initialCrop }));
    }
  }, [initialCrop]);

  const stopCamera = useCallback(() => {
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((track) => track.stop());
      streamRef.current = null;
    }
    if (videoRef.current) {
      videoRef.current.srcObject = null;
    }
  }, []);

  const revokePhotoUrl = () => {
    if (objectUrlRef.current) {
      URL.revokeObjectURL(objectUrlRef.current);
      objectUrlRef.current = null;
    }
  };

  useEffect(() => {
    return () => {
      stopCamera();
      revokePhotoUrl();
    };
  }, [stopCamera]);

  useEffect(() => {
    if (cameraState === 'active' && videoRef.current && streamRef.current) {
      videoRef.current.srcObject = streamRef.current;
      videoRef.current.play?.().catch(() => {});
    }
  }, [cameraState]);

  const updateField = (key, value) => {
    setInputs((prev) => ({ ...prev, [key]: value }));
    if (validationErrors[key]) {
      setValidationErrors((prev) => {
        const next = { ...prev };
        delete next[key];
        return next;
      });
    }
  };

  const handlePhotoFile = (file) => {
    if (!file) return;
    const check = validatePlantImageFile(file, language);
    if (!check.valid) {
      setPhotoError(check.error);
      return;
    }
    setPhotoError('');
    revokePhotoUrl();
    const url = URL.createObjectURL(file);
    objectUrlRef.current = url;
    setSoilPhoto({ url, name: file.name });
  };

  const startCamera = async () => {
    setCameraError('');
    if (!isCameraApiSupported()) {
      setCameraError(getFriendlyCameraError({ name: 'NotFoundError' }, language));
      return;
    }
    stopCamera();
    setCameraState('starting');
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: { ideal: 'environment' } },
        audio: false,
      });
      streamRef.current = stream;
      setCameraState('active');
    } catch (err) {
      stopCamera();
      setCameraState('idle');
      setCameraError(getFriendlyCameraError(err, language));
    }
  };

  const handleCapture = () => {
    const video = videoRef.current;
    if (!video || !video.videoWidth) return;
    const canvas = document.createElement('canvas');
    canvas.width = video.videoWidth;
    canvas.height = video.videoHeight;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;
    ctx.drawImage(video, 0, 0, canvas.width, canvas.height);

    const applyCaptured = (url) => {
      stopCamera();
      setCameraState('idle');
      setPhotoError('');
      setSoilPhoto({ url, name: `soil-photo-${Date.now()}.jpg` });
    };

    if (typeof canvas.toBlob === 'function') {
      canvas.toBlob(
        (blob) => {
          if (!blob) return;
          revokePhotoUrl();
          const url = URL.createObjectURL(blob);
          objectUrlRef.current = url;
          applyCaptured(url);
        },
        'image/jpeg',
        0.9
      );
    } else {
      applyCaptured(canvas.toDataURL('image/jpeg', 0.9));
    }
  };

  const handleCheckSoil = async (event) => {
    event?.preventDefault();
    if (isChecking) return;

    setIsChecking(true);
    setValidationErrors({});
    try {
      const photoEstimate = soilPhoto?.url
        ? await analyzeSoilPhotoInBrowser(soilPhoto.url, language)
        : null;
      const evaluation = evaluateSoilFertility({
        inputs,
        photoEstimate,
        language,
      });

      if (!evaluation.valid) {
        setValidationErrors(evaluation.errors);
        setReport(null);
      } else {
        setReport(evaluation.report);
      }
    } finally {
      setIsChecking(false);
    }
  };

  const handleClear = () => {
    stopCamera();
    setCameraState('idle');
    revokePhotoUrl();
    setSoilPhoto(null);
    setPhotoError('');
    setValidationErrors({});
    setReport(null);
    setInputs({
      crop: '',
      location: '',
      measurementSource: 'user-entered',
      ph: '',
      moisture: '',
      temperature: '',
      soilType: 'unknown',
      npkUnit: 'kg/ha',
      nitrogen: '',
      phosphorus: '',
      potassium: '',
    });
  };

  const handleEditInputs = () => {
    formRef.current?.scrollIntoView({ behavior: 'smooth', block: 'start' });
    const firstInput = formRef.current?.querySelector('input, select');
    firstInput?.focus({ preventScroll: true });
  };

  const errorEntries = Object.entries(validationErrors);

  return (
    <section
      id="soil-scanner"
      ref={soilRef}
      tabIndex={-1}
      className="section soil-page-section animate-in"
      aria-labelledby={headingId}
    >
      <div className="container">
        <div className="soil-page-header-row">
          <div className="section-header soil-page-header">
            <span className="section-eyebrow">
              <span className="eyebrow-dot" aria-hidden="true" />
              {t.eyebrow}
            </span>
            <h1 id={headingId} className="section-title">
              {t.title}
            </h1>
            <p className="section-subtitle">{t.subtitle}</p>
          </div>

          {onGoToPlantScanner && (
            <button type="button" className="btn btn-secondary" onClick={onGoToPlantScanner}>
              <ScanLine size={16} aria-hidden="true" />
              {t.backToPlantScannerBtn}
            </button>
          )}
        </div>

        <div className="soil-honest-banner" role="note">
          <AlertTriangle size={18} aria-hidden="true" />
          <p>{t.honestBanner}</p>
        </div>

        <form ref={formRef} className="soil-form-shell" onSubmit={handleCheckSoil} noValidate>
          <div className="soil-form-grid">
            <div className="soil-form-field">
              <label htmlFor="soil-crop-input" className="soil-label">
                {t.cropLabel}
              </label>
              <input
                id="soil-crop-input"
                type="text"
                className="soil-input"
                placeholder={t.cropPlaceholder}
                value={inputs.crop}
                onChange={(e) => updateField('crop', e.target.value)}
              />
            </div>

            <div className="soil-form-field">
              <label htmlFor="soil-location-input" className="soil-label">
                {t.locationLabel}
              </label>
              <input
                id="soil-location-input"
                type="text"
                className="soil-input"
                placeholder={t.locationPlaceholder}
                value={inputs.location}
                onChange={(e) => updateField('location', e.target.value)}
              />
            </div>

            <div className="soil-form-field soil-form-wide">
              <span className="soil-label">{t.sourceLabel}</span>
              <div className="soil-source-toggle" role="group" aria-label={t.sourceLabel}>
                {['user-entered', 'sensor-measured'].map((src) => (
                  <button
                    key={src}
                    type="button"
                    className={`soil-toggle-btn ${inputs.measurementSource === src ? 'is-active' : ''}`}
                    aria-pressed={inputs.measurementSource === src}
                    onClick={() => updateField('measurementSource', src)}
                  >
                    {t.sourceOptions[src]}
                  </button>
                ))}
              </div>
            </div>

            <div className="soil-form-field">
              <label htmlFor="soil-ph-field" className="soil-label">
                {t.phLabel}
              </label>
              <input
                id="soil-ph-field"
                type="number"
                step="0.1"
                min="3"
                max="10"
                className={`soil-input ${validationErrors.ph ? 'has-error' : ''}`}
                placeholder={t.phPlaceholder}
                value={inputs.ph}
                onChange={(e) => updateField('ph', e.target.value)}
              />
            </div>

            <div className="soil-form-field">
              <label htmlFor="soil-moisture-field" className="soil-label">
                {t.moistureLabel}
              </label>
              <input
                id="soil-moisture-field"
                type="number"
                step="0.5"
                min="0"
                max="100"
                className={`soil-input ${validationErrors.moisture ? 'has-error' : ''}`}
                placeholder={t.moisturePlaceholder}
                value={inputs.moisture}
                onChange={(e) => updateField('moisture', e.target.value)}
              />
            </div>

            <div className="soil-form-field">
              <label htmlFor="soil-temp-field" className="soil-label">
                {t.tempLabel}
              </label>
              <input
                id="soil-temp-field"
                type="number"
                step="0.5"
                min="-10"
                max="60"
                className={`soil-input ${validationErrors.temperature ? 'has-error' : ''}`}
                placeholder={t.tempPlaceholder}
                value={inputs.temperature}
                onChange={(e) => updateField('temperature', e.target.value)}
              />
            </div>

            <div className="soil-form-field">
              <label htmlFor="soil-type-select" className="soil-label">
                {t.soilTypeLabel}
              </label>
              <select
                id="soil-type-select"
                className="soil-input"
                value={inputs.soilType}
                onChange={(e) => updateField('soilType', e.target.value)}
              >
                {SOIL_TYPES.map((stType) => (
                  <option key={stType} value={stType}>
                    {t.soilTypeOptions[stType]}
                  </option>
                ))}
              </select>
            </div>

            <div className="soil-form-field soil-form-wide">
              <label htmlFor="soil-npk-unit" className="soil-label">
                {t.npkUnitLabel}
              </label>
              <select
                id="soil-npk-unit"
                className="soil-input soil-unit-select"
                value={inputs.npkUnit}
                onChange={(e) => updateField('npkUnit', e.target.value)}
              >
                <option value="kg/ha">{t.npkUnitOptions['kg/ha']}</option>
                <option value="ppm">{t.npkUnitOptions.ppm}</option>
              </select>
            </div>

            <div className="soil-npk-row soil-form-wide">
              <div className="soil-form-field">
                <label htmlFor="soil-n-field" className="soil-label">
                  {t.nitrogenLabel} ({inputs.npkUnit})
                </label>
                <input
                  id="soil-n-field"
                  type="number"
                  step="1"
                  min="0"
                  className={`soil-input ${validationErrors.nitrogen ? 'has-error' : ''}`}
                  placeholder={inputs.npkUnit === 'ppm' ? 'e.g., 140' : 'e.g., 260'}
                  value={inputs.nitrogen}
                  onChange={(e) => updateField('nitrogen', e.target.value)}
                />
              </div>

              <div className="soil-form-field">
                <label htmlFor="soil-p-field" className="soil-label">
                  {t.phosphorusLabel} ({inputs.npkUnit})
                </label>
                <input
                  id="soil-p-field"
                  type="number"
                  step="0.5"
                  min="0"
                  className={`soil-input ${validationErrors.phosphorus ? 'has-error' : ''}`}
                  placeholder={inputs.npkUnit === 'ppm' ? 'e.g., 12' : 'e.g., 18'}
                  value={inputs.phosphorus}
                  onChange={(e) => updateField('phosphorus', e.target.value)}
                />
              </div>

              <div className="soil-form-field">
                <label htmlFor="soil-k-field" className="soil-label">
                  {t.potassiumLabel} ({inputs.npkUnit})
                </label>
                <input
                  id="soil-k-field"
                  type="number"
                  step="1"
                  min="0"
                  className={`soil-input ${validationErrors.potassium ? 'has-error' : ''}`}
                  placeholder={inputs.npkUnit === 'ppm' ? 'e.g., 85' : 'e.g., 190'}
                  value={inputs.potassium}
                  onChange={(e) => updateField('potassium', e.target.value)}
                />
              </div>
            </div>
          </div>

          {/* Optional Soil Photo Upload or Camera */}
          <div className="soil-photo-box">
            <div className="soil-photo-head">
              <div>
                <h2 className="soil-photo-title">{t.photoTitle}</h2>
                <p className="soil-photo-copy">{t.photoCopy}</p>
              </div>
              <div className="soil-photo-actions">
                <input
                  ref={fileInputRef}
                  type="file"
                  accept=".jpg,.jpeg,.png,.webp,image/jpeg,image/png,image/webp"
                  className="sr-only"
                  onChange={(e) => {
                    const f = e.target.files?.[0];
                    if (f) handlePhotoFile(f);
                    e.target.value = '';
                  }}
                />
                <button
                  type="button"
                  className="btn btn-secondary"
                  onClick={() => fileInputRef.current?.click()}
                >
                  <ImagePlus size={16} aria-hidden="true" />
                  {t.uploadPhotoBtn}
                </button>
                <button type="button" className="btn btn-secondary" onClick={startCamera}>
                  <Camera size={16} aria-hidden="true" />
                  {t.takePhotoBtn}
                </button>
              </div>
            </div>

            {cameraState !== 'idle' && (
              <div className="soil-camera-wrap">
                <video ref={videoRef} autoPlay playsInline muted className="soil-camera-video" />
                <div className="soil-camera-controls">
                  <button
                    type="button"
                    className="btn btn-primary"
                    onClick={handleCapture}
                    disabled={cameraState !== 'active'}
                  >
                    <Camera size={16} aria-hidden="true" />
                    {t.captureBtn}
                  </button>
                  <button
                    type="button"
                    className="btn btn-ghost"
                    onClick={() => {
                      stopCamera();
                      setCameraState('idle');
                    }}
                  >
                    <X size={16} aria-hidden="true" />
                    {t.closeCameraBtn}
                  </button>
                </div>
              </div>
            )}

            {cameraError && (
              <p className="soil-inline-error" role="alert">
                {cameraError}
              </p>
            )}
            {photoError && (
              <p className="soil-inline-error" role="alert">
                {photoError}
              </p>
            )}

            {soilPhoto && (
              <div className="soil-photo-preview-row">
                <img src={soilPhoto.url} alt={soilPhoto.name} className="soil-photo-thumb" />
                <div className="soil-photo-meta">
                  <span className="soil-source-badge badge-visual">
                    {t.sourceBadgeLabels['visual estimate']}
                  </span>
                  <p>{soilPhoto.name}</p>
                  <button
                    type="button"
                    className="btn btn-ghost"
                    onClick={() => {
                      revokePhotoUrl();
                      setSoilPhoto(null);
                    }}
                  >
                    <Trash2 size={15} aria-hidden="true" />
                    {t.removePhotoBtn}
                  </button>
                </div>
              </div>
            )}
          </div>

          {errorEntries.length > 0 && (
            <div className="soil-error-alert" role="alert">
              <AlertCircle size={18} aria-hidden="true" />
              <div>
                <p className="soil-error-title">{t.validationErrorTitle}</p>
                <ul>
                  {errorEntries.map(([key, msg]) => (
                    <li key={key}>{msg}</li>
                  ))}
                </ul>
              </div>
            </div>
          )}

          <div className="soil-submit-row">
            <button type="submit" className="btn btn-primary soil-check-btn" disabled={isChecking}>
              {isChecking ? (
                <>
                  <Loader2 size={18} className="spin-icon" aria-hidden="true" />
                  {t.checkingBtn}
                </>
              ) : (
                <>
                  <Droplets size={18} aria-hidden="true" />
                  {t.checkSoilBtn}
                </>
              )}
            </button>

            <button type="button" className="btn btn-ghost" onClick={handleClear}>
              {t.clearAllBtn}
            </button>
          </div>
        </form>

        {report && (
          <div className="soil-report-shell animate-in" role="region" aria-label={t.resultTitle}>
            <div className="soil-report-top">
              <div>
                <h2 className="soil-report-title">{t.resultTitle}</h2>
                <p className="soil-report-summary">{report.summary}</p>
              </div>
              <button type="button" className="btn btn-secondary" onClick={handleEditInputs}>
                <Edit3 size={16} aria-hidden="true" />
                {t.editInputsBtn}
              </button>
            </div>

            {report.needsLabTestNotice && (
              <div className="soil-lab-notice" role="note">
                <FlaskConical size={18} aria-hidden="true" />
                <p>{t.labNeededBanner}</p>
              </div>
            )}

            {report.photoEstimate && (
              <div className="soil-photo-result-card">
                <div className="soil-card-head">
                  <h3>{t.photoEstimateHeading}</h3>
                  <span className="soil-source-badge badge-visual">
                    {t.sourceBadgeLabels['visual estimate']}
                  </span>
                </div>
                <ul className="soil-list">
                  {report.photoEstimate.observations.map((obs) => (
                    <li key={obs}>
                      <Info size={16} aria-hidden="true" />
                      <span>{obs}</span>
                    </li>
                  ))}
                </ul>
                <p className="soil-limit-note">{report.photoEstimate.limitationNote}</p>
              </div>
            )}

            {report.parameters.length > 0 && (
              <div className="soil-params-block">
                <h3 className="soil-block-heading">{t.parametersHeading}</h3>
                <div className="soil-params-grid">
                  {report.parameters.map((param) => (
                    <article key={param.id} className={`soil-param-card tone-${param.status}`}>
                      <div className="soil-param-top">
                        <span className="soil-param-name">{param.label}</span>
                        <span
                          className={`soil-source-badge ${
                            param.sourceTag === 'sensor-measured' ? 'badge-sensor' : 'badge-user'
                          }`}
                        >
                          {t.sourceBadgeLabels[param.sourceTag] || param.sourceTag}
                        </span>
                      </div>
                      <p className="soil-param-value">{param.valueText}</p>
                      <p className="soil-param-expl">{param.explanation}</p>
                    </article>
                  ))}
                </div>
              </div>
            )}

            <div className="soil-report-columns">
              <article className="soil-info-panel">
                <h3>{t.concernsHeading}</h3>
                {report.concerns.length > 0 ? (
                  <ul className="soil-list">
                    {report.concerns.map((c) => (
                      <li key={c}>
                        <AlertTriangle size={16} aria-hidden="true" />
                        <span>{c}</span>
                      </li>
                    ))}
                  </ul>
                ) : (
                  <p className="soil-muted-note">
                    {report.needsLabTestNotice
                      ? t.labNeededBanner
                      : language === 'kn'
                        ? 'ನಮೂದಿಸಿದ ಮೌಲ್ಯಗಳಲ್ಲಿ ದೊಡ್ಡ ಸಮಸ್ಯೆ ಕಂಡುಬಂದಿಲ್ಲ.'
                        : 'No major threshold concerns flagged in the provided readings.'}
                  </p>
                )}
              </article>

              <article className="soil-info-panel">
                <h3>{t.missingHeading}</h3>
                {report.missingFields.length > 0 ? (
                  <ul className="soil-list">
                    {report.missingFields.map((m) => (
                      <li key={m}>
                        <Info size={16} aria-hidden="true" />
                        <span>{m}</span>
                      </li>
                    ))}
                  </ul>
                ) : (
                  <p className="soil-muted-note">
                    {language === 'kn'
                      ? 'ಎಲ್ಲಾ ಪ್ರಮುಖ ಮಣ್ಣು ವಿವರಗಳನ್ನು ನಮೂದಿಸಲಾಗಿದೆ.'
                      : 'All core soil check fields were supplied.'}
                  </p>
                )}
              </article>
            </div>

            {report.cropGuidance && (
              <article className="soil-crop-card">
                <div className="soil-card-head">
                  <h3>
                    <Sprout size={18} aria-hidden="true" /> {t.cropGuidanceHeading}:{' '}
                    {report.cropGuidance.cropName}
                  </h3>
                </div>
                <ul className="soil-list">
                  {report.cropGuidance.notes.map((n) => (
                    <li key={n}>
                      <CheckCircle2 size={16} aria-hidden="true" />
                      <span>{n}</span>
                    </li>
                  ))}
                </ul>
              </article>
            )}

            <article className="soil-info-panel">
              <h3>{t.generalGuidanceHeading}</h3>
              <ul className="soil-list">
                {report.generalGuidance.map((g) => (
                  <li key={g}>
                    <CheckCircle2 size={16} aria-hidden="true" />
                    <span>{g}</span>
                  </li>
                ))}
              </ul>
            </article>

            <div className="soil-fertilizer-disclaimer" role="note">
              <AlertTriangle size={18} aria-hidden="true" />
              <p>{report.fertilizerDisclaimer}</p>
            </div>
          </div>
        )}
      </div>
    </section>
  );
}
