import { useState } from 'react';
import {
  AlertTriangle,
  Bug,
  Camera,
  CheckCircle2,
  Crop,
  Droplets,
  FlaskConical,
  HelpCircle,
  HeartHandshake,
  ImagePlus,
  Info,
  MapPin,
  Mic,
  PawPrint,
  RotateCcw,
  ShieldAlert,
  ShieldCheck,
  Sparkles,
  Sprout,
  Sun,
  UserCheck,
  Utensils,
} from 'lucide-react';
import { useLanguage } from '../i18n/LanguageContext';
import { TRANSLATIONS } from '../i18n/translations';
import {
  buildContextualGuidance,
  buildTreatmentAndCarePlan,
} from '../utils/treatmentGuidance';
import StressFingerprintCard from './StressFingerprintCard';
import './ResultsSection.css';

export default function ResultsSection({
  result,
  previewUrl,
  isCropped = false,
  initialPlantType = '',
  fields = [],
  selectedFieldId = '',
  scanHistory = [],
  currentScanId = '',
  currentPlantIdentifier = '',
  onSavePlantIdentifier,
  onSaveToField,
  onOpenFieldTracker,
  onReset,
  onChooseAnother,
  onCropImage,
  onRetakePhoto,
  onResetToOriginal,
  onAskAssistant,
  resultsRef,
  embedded = false,
}) {
  const { language } = useLanguage();
  const t = TRANSLATIONS[language].results;
  const tScanner = TRANSLATIONS[language].scanner;

  const [plantTypeInput, setPlantTypeInput] = useState(() => initialPlantType || '');
  const [growingSetting, setGrowingSetting] = useState('');
  const [locationInput, setLocationInput] = useState('');
  const [chosenFieldId, setChosenFieldId] = useState(
    () => selectedFieldId || fields[0]?.id || ''
  );
  const [savedFieldName, setSavedFieldName] = useState('');

  if (!result) return null;

  const needsImprovement = result.isClearImage === false || result.imageQuality?.passed === false;

  if (needsImprovement) {
    const qualityScore = Number.isFinite(Number(result.imageQuality?.score))
      ? Math.max(0, Math.min(100, Math.round(Number(result.imageQuality.score))))
      : 28;
    const reasonText =
      result.imageQuality?.reasons?.[0] ||
      result.imageQualityNote ||
      result.summary ||
      t.unclearFallback;

    return (
      <section
        id={embedded ? undefined : 'results'}
        ref={resultsRef}
        tabIndex={-1}
        className={`section results-section animate-in ${embedded ? 'is-embedded' : ''}`}
        aria-labelledby={embedded ? undefined : 'results-heading'}
      >
        <div className="container">
          <div className="results-shell photo-improvement-shell">
            <div className="results-topbar">
              <div className="results-badges">
                <span className="demo-badge">
                  <AlertTriangle size={15} aria-hidden="true" />
                  {t.improvementBadge}
                </span>
                {isCropped && <span className="database-badge">{tScanner.croppedBadge}</span>}
              </div>

              <div className="results-top-actions">
                <button
                  type="button"
                  className="btn btn-primary"
                  onClick={onChooseAnother || onReset}
                >
                  <ImagePlus size={16} aria-hidden="true" />
                  {t.chooseAnotherBtn}
                </button>
              </div>
            </div>

            <div className="results-hero-grid">
              <div className="results-thumb-wrap">
                {previewUrl && (
                  <img
                    src={previewUrl}
                    alt={result.analyzedFileName}
                    className="results-thumb"
                  />
                )}
                <p className="results-filename">
                  {t.checkedPrefix} {result.analyzedFileName}
                </p>
              </div>

              <div className="results-summary-col">
                <h2 id={embedded ? undefined : 'results-heading'} className="results-disease-title">
                  {t.improvementTitle}
                </h2>
                <p className="improvement-subtitle">{t.improvementSubtitle}</p>

                <div className="unclear-image-banner" role="alert">
                  <AlertTriangle size={18} aria-hidden="true" />
                  <div>
                    <strong>{t.unclearLead}</strong> {reasonText}
                  </div>
                </div>

                <div
                  className="confidence-box is-quality-box"
                  aria-label={`${t.imageQualityScoreLabel}: ${qualityScore}%`}
                >
                  <div className="confidence-header">
                    <span className="confidence-label">{t.imageQualityScoreLabel}</span>
                    <span className="confidence-value quality-score-value">
                      {qualityScore}/100
                      {result.imageQuality?.label ? ` · ${result.imageQuality.label}` : ''}
                    </span>
                  </div>
                  <div
                    className="confidence-track"
                    role="progressbar"
                    aria-valuenow={qualityScore}
                    aria-valuemin={0}
                    aria-valuemax={100}
                  >
                    <div
                      className="confidence-fill tone-caution"
                      style={{ width: `${qualityScore}%` }}
                    />
                  </div>
                  <p className="confidence-note">{t.diseaseConfidenceWithheld}</p>
                </div>

                <div className="improvement-tips-card" aria-label={t.improvementTipsHeading}>
                  <div className="improvement-tips-head">
                    <Sun size={16} aria-hidden="true" />
                    <span>{t.improvementTipsHeading}</span>
                  </div>
                  <ul className="improvement-tips-list">
                    {tScanner.framingTips.map((tip) => (
                      <li key={tip}>
                        <CheckCircle2 size={15} aria-hidden="true" />
                        <span>{tip}</span>
                      </li>
                    ))}
                  </ul>
                </div>

                <div className="improvement-actions">
                  <button
                    type="button"
                    className="btn btn-primary"
                    onClick={onChooseAnother || onReset}
                  >
                    <ImagePlus size={16} aria-hidden="true" />
                    {t.chooseAnotherBtn}
                  </button>

                  {onCropImage && previewUrl && (
                    <button
                      type="button"
                      className="btn btn-secondary"
                      onClick={onCropImage}
                    >
                      <Crop size={16} aria-hidden="true" />
                      {t.cropCurrentBtn}
                    </button>
                  )}

                  {onRetakePhoto && (
                    <button
                      type="button"
                      className="btn btn-secondary"
                      onClick={onRetakePhoto}
                    >
                      <Camera size={16} aria-hidden="true" />
                      {t.retakeCameraBtn}
                    </button>
                  )}

                  {isCropped && onResetToOriginal && (
                    <button
                      type="button"
                      className="btn btn-ghost"
                      onClick={onResetToOriginal}
                    >
                      <RotateCcw size={16} aria-hidden="true" />
                      {t.restoreOriginalBtn}
                    </button>
                  )}
                </div>
              </div>
            </div>

            <StressFingerprintCard
              fingerprint={result.stressFingerprint}
              currentScanId={currentScanId}
              initialPlantIdentifier={currentPlantIdentifier || plantTypeInput || result.plantName}
              selectedFieldId={selectedFieldId}
              fields={fields}
              scanHistory={scanHistory}
              onSavePlantIdentifier={onSavePlantIdentifier}
            />
          </div>
        </div>
      </section>
    );
  }

  const isHealthy = result.statusTone === 'healthy';
  const treatment = result.treatment || {};
  const hasProducts = Array.isArray(treatment.productOptions) && treatment.productOptions.length > 0;
  const displayConfidence =
    result.diseaseConfidence !== null && result.diseaseConfidence !== undefined
      ? result.diseaseConfidence
      : result.confidence ?? 0;

  const { notes: contextNotes, extensionSuggestion } = buildContextualGuidance({
    plantType: plantTypeInput,
    growingSetting,
    location: locationInput,
    hasProductOptions: hasProducts,
    language,
  });

  const carePlan = buildTreatmentAndCarePlan({
    result,
    plantType: plantTypeInput,
    growingSetting,
    location: locationInput,
    language,
  });

  return (
    <section
      id={embedded ? undefined : 'results'}
      ref={resultsRef}
      tabIndex={-1}
      className={`section results-section animate-in ${embedded ? 'is-embedded' : ''}`}
      aria-labelledby={embedded ? undefined : 'results-heading'}
    >
      <div className="container">
        <div className="results-shell">
          <div className="results-topbar">
            <div className="results-badges">
              {result.isDemo ? (
                <span className="demo-badge">
                  <FlaskConical size={15} aria-hidden="true" />
                  {t.demoBadge}
                </span>
              ) : (
                <span className="ai-badge">
                  <Sparkles size={15} aria-hidden="true" />
                  {t.aiBadgePrefix}
                  {result.provider ? ` · ${result.provider}` : ''}
                </span>
              )}
              <span className="database-badge">
                <Info size={15} aria-hidden="true" />
                {t.dbBadge}
              </span>
              <span className={`status-pill tone-${result.statusTone}`}>
                {isHealthy ? (
                  <CheckCircle2 size={15} aria-hidden="true" />
                ) : (
                  <HelpCircle size={15} aria-hidden="true" />
                )}
                {result.severity}
              </span>
            </div>

            <div className="results-top-actions">
              {onAskAssistant && (
                <button type="button" className="btn btn-primary" onClick={onAskAssistant}>
                  <Mic size={16} aria-hidden="true" />
                  {t.askByVoice}
                </button>
              )}
              <button type="button" className="btn btn-secondary results-reset-btn" onClick={onReset}>
                <RotateCcw size={16} aria-hidden="true" />
                {t.scanAnother}
              </button>
            </div>
          </div>

          {result.isClearImage === false && (
            <div className="unclear-image-banner" role="alert">
              <AlertTriangle size={18} aria-hidden="true" />
              <div>
                <strong>{t.unclearLead}</strong> {result.imageQualityNote || t.unclearFallback}
              </div>
            </div>
          )}

          <div className="general-guidance-banner" role="note">
            <AlertTriangle size={18} aria-hidden="true" />
            <p>{result.expertReminder}</p>
          </div>

          <div className="results-hero-grid">
            <div className="results-thumb-wrap">
              <img
                src={previewUrl}
                alt={result.analyzedFileName}
                className="results-thumb"
              />
              <p className="results-filename">
                {t.checkedPrefix} {result.analyzedFileName}
              </p>
            </div>

            <div className="results-summary-col">
              <p className="results-plant-label">
                <Sprout size={16} aria-hidden="true" />
                <span>
                  {t.suspectedPlant} <strong>{result.plantName}</strong>
                </span>
              </p>

              <p className="possible-diagnosis-kicker">{t.possibleDiagnosis}</p>
              <h2 id="results-heading" className="results-disease-title">
                {result.possibleDisease}
              </h2>

              <p className="results-summary-copy">{result.summary}</p>

              <div
                className="confidence-box"
                aria-label={`${t.confidenceLabel}: ${displayConfidence}%`}
              >
                <div className="confidence-header">
                  <span className="confidence-label">{t.confidenceLabel}</span>
                  <span className="confidence-value">
                    {displayConfidence}% · {result.confidenceLabel}
                  </span>
                </div>
                <div
                  className="confidence-track"
                  role="progressbar"
                  aria-valuenow={displayConfidence}
                  aria-valuemin={0}
                  aria-valuemax={100}
                >
                  <div
                    className={`confidence-fill tone-${result.statusTone}`}
                    style={{ width: `${displayConfidence}%` }}
                  />
                </div>
                <p className="confidence-note">
                  {result.uncertaintyNote || t.confidenceFallback}
                </p>
                {Array.isArray(result.alternativePossibilities) &&
                  result.alternativePossibilities.length > 0 && (
                    <p className="alternatives-note">
                      <strong>{t.alternativesLabel}</strong>{' '}
                      {result.alternativePossibilities.join(' · ')}
                    </p>
                  )}
              </div>
            </div>
          </div>

          <article className="symptoms-panel">
            <h3 className="result-card-title">{t.symptomsTitle}</h3>
            <ul className="symptoms-list">
              {result.symptoms.map((symptom) => (
                <li key={symptom}>
                  <CheckCircle2 size={18} aria-hidden="true" />
                  <span>{symptom}</span>
                </li>
              ))}
            </ul>
          </article>

          <div className="treatment-section" aria-labelledby="treatment-and-care-heading">
            <div className="treatment-header">
              <div className="treatment-header-top">
                <div>
                  <span className="treatment-eyebrow">{t.treatmentEyebrow}</span>
                  <h3 id="treatment-and-care-heading" className="treatment-title">
                    {t.treatmentTitle}
                  </h3>
                </div>
                <span
                  className={`care-status-pill ${
                    carePlan.hasVerifiedTreatment && !carePlan.isUncertainResult
                      ? 'is-verified'
                      : 'is-general'
                  }`}
                >
                  {carePlan.hasVerifiedTreatment && !carePlan.isUncertainResult ? (
                    <ShieldCheck size={15} aria-hidden="true" />
                  ) : (
                    <Info size={15} aria-hidden="true" />
                  )}
                  {carePlan.hasVerifiedTreatment && !carePlan.isUncertainResult
                    ? t.verifiedSourceBadge
                    : t.generalCareOnlyBadge}
                </span>
              </div>
              <p className="treatment-subtitle">{t.treatmentSubtitle}</p>
              <p className="possible-only-note">
                <AlertTriangle size={15} aria-hidden="true" />
                <span>{t.possibleNotConfirmed}</span>
              </p>
            </div>

            {(!carePlan.hasVerifiedTreatment || carePlan.isUncertainResult) && (
              <div className="care-uncertain-banner" role="note">
                <AlertTriangle size={18} aria-hidden="true" />
                <div>
                  <strong>{t.unavailableOrUncertainTitle}</strong>
                  <p>{t.unavailableOrUncertainBody}</p>
                </div>
              </div>
            )}

            {carePlan.cropGuidance.matched && (
              <article className="crop-care-card">
                <div className="card-heading-row">
                  <span className="card-icon-badge" aria-hidden="true">
                    <Sprout size={18} />
                  </span>
                  <h4 className="result-card-title">
                    {t.cropCareTitle(carePlan.cropGuidance.cropName)}
                  </h4>
                </div>
                <ul className="symptoms-list">
                  {carePlan.cropGuidance.tips.map((tip) => (
                    <li key={tip}>
                      <CheckCircle2 size={18} aria-hidden="true" />
                      <span>{tip}</span>
                    </li>
                  ))}
                </ul>
                {carePlan.cropGuidance.monitorTip && (
                  <p className="crop-care-monitor">{carePlan.cropGuidance.monitorTip}</p>
                )}
                <p className="crop-care-source">
                  {t.cropCareSourcePrefix} <code>{carePlan.cropGuidance.sourceLabel}</code>
                </p>
              </article>
            )}

            <div className="context-prompt-card" aria-labelledby="tailor-guidance-heading">
              <div className="context-prompt-top">
                <MapPin size={18} aria-hidden="true" />
                <div>
                  <h4 id="tailor-guidance-heading" className="context-prompt-title">
                    {t.tailorHeading}
                  </h4>
                  <p className="context-prompt-desc">{result.contextPromptReason}</p>
                </div>
              </div>

              <div className="context-form-grid">
                <div className="context-field">
                  <label htmlFor="plant-type-input" className="context-label">
                    {t.plantTypeLabel}
                  </label>
                  <input
                    id="plant-type-input"
                    type="text"
                    className="context-input"
                    placeholder={t.plantTypePlaceholder}
                    value={plantTypeInput}
                    onChange={(e) => setPlantTypeInput(e.target.value)}
                  />
                </div>

                <div className="context-field">
                  <label htmlFor="location-input" className="context-label">
                    {t.locationLabel}
                  </label>
                  <input
                    id="location-input"
                    type="text"
                    className="context-input"
                    placeholder={t.locationPlaceholder}
                    value={locationInput}
                    onChange={(e) => setLocationInput(e.target.value)}
                  />
                </div>
              </div>

              <div className="setting-chips" role="group" aria-label={t.plantTypeLabel}>
                {t.growingOptions.map((option) => (
                  <button
                    key={option.id}
                    type="button"
                    className={`setting-chip ${growingSetting === option.id ? 'is-active' : ''}`}
                    aria-pressed={growingSetting === option.id}
                    onClick={() =>
                      setGrowingSetting((prev) => (prev === option.id ? '' : option.id))
                    }
                  >
                    {option.label}
                  </button>
                ))}
              </div>

              {contextNotes.length > 0 && (
                <ul className="context-notes-list" aria-live="polite">
                  {contextNotes.map((note) => (
                    <li key={note}>{note}</li>
                  ))}
                </ul>
              )}
            </div>

            <div className="results-columns">
              <article className="result-card">
                <div className="card-heading-row">
                  <span className="card-icon-badge" aria-hidden="true">
                    <Sparkles size={18} />
                  </span>
                  <h4 className="result-card-title">{t.immediateTitle}</h4>
                </div>
                <p className="result-card-intro">{t.immediateIntro}</p>
                <ol className="care-steps-list">
                  {treatment.immediateSteps?.map((step, index) => (
                    <li key={step}>
                      <span className="care-step-num" aria-hidden="true">
                        {index + 1}
                      </span>
                      <span>{step}</span>
                    </li>
                  ))}
                </ol>
              </article>

              <article className="result-card">
                <div className="card-heading-row">
                  <span className="card-icon-badge" aria-hidden="true">
                    <Droplets size={18} />
                  </span>
                  <h4 className="result-card-title">{t.lowRiskTitle}</h4>
                </div>
                <p className="result-card-intro">{t.lowRiskIntro}</p>
                <ol className="care-steps-list">
                  {treatment.lowRiskOptions?.map((step, index) => (
                    <li key={step}>
                      <span className="care-step-num" aria-hidden="true">
                        {index + 1}
                      </span>
                      <span>{step}</span>
                    </li>
                  ))}
                </ol>
              </article>
            </div>

            <article className="product-guidance-card">
              <div className="card-heading-row">
                <span className="card-icon-badge" aria-hidden="true">
                  <ShieldCheck size={18} />
                </span>
                <h4 className="result-card-title">{t.productsTitle}</h4>
              </div>

              {carePlan.showVerifiedProducts ? (
                <>
                  <p className="result-card-intro">{t.productsIntro}</p>
                  <div className="product-options-grid">
                    {treatment.productOptions.map((item) => (
                      <div key={item.category} className="product-option-box">
                        <h5 className="product-category-name">{item.category}</h5>
                        <p className="product-high-level">{item.highLevelUse}</p>
                        <p className="product-label-rule">{item.labelReminder}</p>
                      </div>
                    ))}
                  </div>
                  <p className="product-compliance-note">{t.productsCompliance}</p>
                </>
              ) : (
                <p className="result-card-intro no-spray-note">
                  {isHealthy ? t.noSprayNote : t.unavailableOrUncertainBody}
                </p>
              )}
              <p className="no-medicine-disclaimer">{t.noMedicineGuaranteeNote}</p>
            </article>

            {treatment.safetyGuidance && (
              <article className="safety-guidance-card">
                <div className="card-heading-row">
                  <span className="card-icon-badge safety-badge" aria-hidden="true">
                    <HeartHandshake size={18} />
                  </span>
                  <h4 className="result-card-title">{t.safetyTitle}</h4>
                </div>

                <div className="safety-grid">
                  <div className="safety-item">
                    <div className="safety-item-head">
                      <UserCheck size={16} aria-hidden="true" />
                      <span>{t.safetyLabels.people}</span>
                    </div>
                    <p>{treatment.safetyGuidance.people}</p>
                  </div>

                  <div className="safety-item">
                    <div className="safety-item-head">
                      <PawPrint size={16} aria-hidden="true" />
                      <span>{t.safetyLabels.pets}</span>
                    </div>
                    <p>{treatment.safetyGuidance.pets}</p>
                  </div>

                  <div className="safety-item">
                    <div className="safety-item-head">
                      <Bug size={16} aria-hidden="true" />
                      <span>{t.safetyLabels.pollinators}</span>
                    </div>
                    <p>{treatment.safetyGuidance.pollinators}</p>
                  </div>

                  <div className="safety-item">
                    <div className="safety-item-head">
                      <Utensils size={16} aria-hidden="true" />
                      <span>{t.safetyLabels.edibleCrops}</span>
                    </div>
                    <p>{treatment.safetyGuidance.edibleCrops}</p>
                  </div>
                </div>
              </article>
            )}

            <article className="prevention-card">
              <h4 className="result-card-title">{t.preventionTitle}</h4>
              <ul className="symptoms-list">
                {treatment.preventionSteps?.map((step) => (
                  <li key={step}>
                    <CheckCircle2 size={18} aria-hidden="true" />
                    <span>{step}</span>
                  </li>
                ))}
              </ul>
            </article>

            {result.kaggleGrounding?.matched && (
              <article className="kaggle-match-card">
                <h4 className="result-card-title">
                  {t.kaggleTitle(result.kaggleGrounding.cropType, result.kaggleGrounding.diseaseName)}
                </h4>
                <p className="result-card-intro">
                  {t.kaggleIntroPrefix} <code>{result.kaggleGrounding.sourceDataset}</code> (
                  {result.kaggleGrounding.diseaseCategory} · {t.kaggleAffectedPart}{' '}
                  {result.kaggleGrounding.affectedPlantPart}).
                </p>
                <dl className="kaggle-match-grid">
                  <div>
                    <dt>{t.kaggleLabels.symptoms}</dt>
                    <dd>{result.kaggleGrounding.referenceSymptoms}</dd>
                  </div>
                  <div>
                    <dt>{t.kaggleLabels.bio}</dt>
                    <dd>{result.kaggleGrounding.biologicalControl}</dd>
                  </div>
                  <div>
                    <dt>{t.kaggleLabels.chemical}</dt>
                    <dd>{result.kaggleGrounding.chemicalControlCategory}</dd>
                  </div>
                  <div>
                    <dt>{t.kaggleLabels.prevention}</dt>
                    <dd>{result.kaggleGrounding.preventionMethod}</dd>
                  </div>
                </dl>
              </article>
            )}
          </div>

          {onSaveToField && (
            <div className="field-save-bar">
              <div className="field-save-head">
                <MapPin size={17} aria-hidden="true" />
                <strong>{t.saveToFieldTitle}</strong>
              </div>
              {fields.length > 0 ? (
                <div className="field-save-controls">
                  <select
                    aria-label={t.saveToFieldChoose}
                    className="context-input field-save-select"
                    value={chosenFieldId || fields[0].id}
                    onChange={(e) => {
                      setChosenFieldId(e.target.value);
                      setSavedFieldName('');
                    }}
                  >
                    {fields.map((f) => (
                      <option key={f.id} value={f.id}>
                        {f.name} ({f.crop})
                      </option>
                    ))}
                  </select>
                  <button
                    type="button"
                    className="btn btn-secondary"
                    onClick={() => {
                      const targetId = chosenFieldId || fields[0].id;
                      const match = fields.find((f) => f.id === targetId);
                      onSaveToField(targetId, result);
                      if (match) setSavedFieldName(match.name);
                    }}
                  >
                    {t.saveToFieldBtn}
                  </button>
                  {savedFieldName && (
                    <span className="field-saved-pill">{t.savedToFieldBadge(savedFieldName)}</span>
                  )}
                </div>
              ) : (
                <button
                  type="button"
                  className="btn btn-secondary"
                  onClick={() => onOpenFieldTracker?.()}
                >
                  {t.noFieldsCreateBtn}
                </button>
              )}
            </div>
          )}

          <StressFingerprintCard
            fingerprint={result.stressFingerprint || null}
            currentScanId={currentScanId}
            initialPlantIdentifier={currentPlantIdentifier || plantTypeInput || result.plantName}
            selectedFieldId={selectedFieldId}
            fields={fields}
            scanHistory={scanHistory}
            onSavePlantIdentifier={onSavePlantIdentifier}
          />

          <div className="expert-reminder" role="note" aria-label={t.expertTitle}>
            <div className="expert-icon" aria-hidden="true">
              <ShieldAlert size={20} />
            </div>
            <div>
              <h3 className="expert-title">{t.expertTitle}</h3>
              <p className="expert-copy">{extensionSuggestion}</p>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
