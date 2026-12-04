import { useEffect, useId, useState } from 'react';
import {
  AlertTriangle,
  ArrowLeft,
  Calendar,
  CheckCircle2,
  FlaskConical,
  HelpCircle,
  History,
  ImageOff,
  Lock,
  ScanLine,
  Sparkles,
  Sprout,
  Trash2,
} from 'lucide-react';
import { useLanguage } from '../i18n/LanguageContext';
import { TRANSLATIONS } from '../i18n/translations';
import ResultsSection from './ResultsSection';
import './ScanHistoryPage.css';

export function formatScanDate(isoString, language = 'en') {
  if (!isoString) return '';
  const date = new Date(isoString);
  if (Number.isNaN(date.getTime())) return '';

  try {
    return new Intl.DateTimeFormat(language === 'kn' ? 'kn-IN' : 'en-US', {
      dateStyle: 'medium',
      timeStyle: 'short',
    }).format(date);
  } catch {
    return date.toLocaleString();
  }
}

export default function ScanHistoryPage({
  scans,
  isLoading,
  selectedScanId,
  fields = [],
  onSavePlantIdentifier,
  onSelectScan,
  onCloseScan,
  onDeleteScan,
  onClearAll,
  onGoToScanner,
  onAskAssistant,
  historyRef,
}) {
  const { language } = useLanguage();
  const t = TRANSLATIONS[language].history;
  const tResults = TRANSLATIONS[language].results;

  const [confirmClearAll, setConfirmClearAll] = useState(false);
  const headingId = useId();

  const selectedScan = scans.find((scan) => scan.id === selectedScanId) || null;

  useEffect(() => {
    if (scans.length === 0) {
      setConfirmClearAll(false);
    }
  }, [scans.length]);

  const handleDeleteSingle = (scanId) => {
    if (selectedScanId === scanId) {
      onCloseScan();
    }
    onDeleteScan(scanId);
  };

  if (selectedScan) {
    const formattedDate = formatScanDate(selectedScan.scannedAt, language);
    const plantLabel = selectedScan.plantName || t.plantNotIdentified;

    return (
      <section
        id="history"
        ref={historyRef}
        tabIndex={-1}
        className="section history-section animate-in"
        aria-labelledby={headingId}
      >
        <div className="container">
          <div className="history-detail-bar">
            <div className="history-detail-bar-top">
              <button type="button" className="btn btn-secondary" onClick={onCloseScan}>
                <ArrowLeft size={16} aria-hidden="true" />
                {t.detailBackBtn}
              </button>

              <div className="history-detail-meta">
                {formattedDate && (
                  <span className="history-date-pill">
                    <Calendar size={14} aria-hidden="true" />
                    {tResults.savedOnPrefix}: {formattedDate}
                  </span>
                )}
                <button
                  type="button"
                  className="btn history-delete-btn"
                  onClick={() => handleDeleteSingle(selectedScan.id)}
                  aria-label={t.deleteAria(selectedScan.possibleDisease || plantLabel)}
                >
                  <Trash2 size={16} aria-hidden="true" />
                  {tResults.deleteScan}
                </button>
              </div>
            </div>

            <div className="history-detail-notice" role="note">
              <AlertTriangle size={17} aria-hidden="true" />
              <div>
                <h1 id={headingId} className="sr-only">
                  {t.detailSavedLabel}: {selectedScan.possibleDisease || plantLabel}
                </h1>
                <p>{t.detailNotConfirmedNote}</p>
              </div>
            </div>
          </div>
        </div>

        <ResultsSection
          key={`history-${selectedScan.id}-${language}`}
          result={
            selectedScan.stressFingerprint && !selectedScan.analysis?.stressFingerprint
              ? { ...selectedScan.analysis, stressFingerprint: selectedScan.stressFingerprint }
              : selectedScan.analysis
          }
          previewUrl={selectedScan.photoDataUrl || selectedScan.thumbnailDataUrl}
          fields={fields}
          selectedFieldId={selectedScan.fieldId || ''}
          scanHistory={scans}
          currentScanId={selectedScan.id}
          currentPlantIdentifier={
            selectedScan.plantIdentifier || selectedScan.plantName || ''
          }
          onSavePlantIdentifier={onSavePlantIdentifier}
          onReset={onGoToScanner}
          onAskAssistant={
            onAskAssistant ? () => onAskAssistant(selectedScan) : undefined
          }
          embedded
        />
      </section>
    );
  }

  return (
    <section
      id="history"
      ref={historyRef}
      tabIndex={-1}
      className="section history-section animate-in"
      aria-labelledby={headingId}
    >
      <div className="container">
        <div className="history-header-row">
          <div className="section-header history-section-header">
            <span className="section-eyebrow">
              <span className="eyebrow-dot" aria-hidden="true" />
              {t.eyebrow}
            </span>
            <h1 id={headingId} className="section-title">
              {t.title}
            </h1>
            <p className="section-subtitle">{t.subtitle}</p>
          </div>

          <div className="history-header-actions">
            <button type="button" className="btn btn-primary" onClick={onGoToScanner}>
              <ScanLine size={17} aria-hidden="true" />
              {t.backToScanner}
            </button>
          </div>
        </div>

        <div className="history-meta-strip">
          <div className="history-meta-badges">
            <span className="history-count-pill">
              <History size={15} aria-hidden="true" />
              {t.countLabel(scans.length)}
            </span>
            <span className="history-privacy-pill">
              <Lock size={14} aria-hidden="true" />
              {t.privacyNote}
            </span>
          </div>

          {scans.length > 0 && !confirmClearAll && (
            <button
              type="button"
              className="btn history-clear-trigger"
              onClick={() => setConfirmClearAll(true)}
            >
              <Trash2 size={15} aria-hidden="true" />
              {t.clearAllBtn}
            </button>
          )}
        </div>

        {confirmClearAll && scans.length > 0 && (
          <div className="history-confirm-bar" role="alert">
            <p>{t.confirmClearAll}</p>
            <div className="history-confirm-actions">
              <button
                type="button"
                className="btn btn-secondary history-confirm-btn"
                onClick={() => setConfirmClearAll(false)}
              >
                {t.cancelBtn}
              </button>
              <button
                type="button"
                className="btn history-delete-btn history-confirm-btn"
                onClick={() => {
                  setConfirmClearAll(false);
                  onClearAll();
                }}
              >
                <Trash2 size={15} aria-hidden="true" />
                {t.confirmDeleteAllBtn}
              </button>
            </div>
          </div>
        )}

        <div className="history-disclaimer-banner" role="note">
          <AlertTriangle size={18} aria-hidden="true" />
          <p>{t.disclaimerBanner}</p>
        </div>

        {isLoading ? (
          <div className="history-empty-card" role="status" aria-live="polite">
            <p className="history-empty-copy">{t.loadingText}</p>
          </div>
        ) : scans.length === 0 ? (
          <div className="history-empty-card">
            <div className="history-empty-icon" aria-hidden="true">
              <History size={30} />
            </div>
            <h2 className="history-empty-title">{t.emptyTitle}</h2>
            <p className="history-empty-copy">{t.emptyCopy}</p>
            <button type="button" className="btn btn-primary" onClick={onGoToScanner}>
              <ScanLine size={18} aria-hidden="true" />
              {t.emptyCta}
            </button>
          </div>
        ) : (
          <div className="history-grid">
            {scans.map((scan) => {
              const formattedDate = formatScanDate(scan.scannedAt, language);
              const isHealthy = scan.statusTone === 'healthy';
              const thumbSrc = scan.thumbnailDataUrl || scan.photoDataUrl;
              const confidenceText =
                scan.confidence !== null && scan.confidence !== undefined
                  ? `${scan.confidence}%`
                  : t.confidenceUnavailable;
              const diagnosisTitle = scan.possibleDisease || t.possibleDiagnosisTag;

              return (
                <article key={scan.id} className="history-card">
                  <button
                    type="button"
                    className="history-card-media"
                    onClick={() => onSelectScan(scan.id)}
                    aria-label={t.openAria(diagnosisTitle)}
                  >
                    {thumbSrc ? (
                      <img
                        src={thumbSrc}
                        alt={scan.fileName || diagnosisTitle}
                        className="history-card-thumb"
                        loading="lazy"
                      />
                    ) : (
                      <div className="history-card-thumb-fallback" aria-hidden="true">
                        <ImageOff size={28} />
                      </div>
                    )}

                    <span className={`history-tone-badge tone-${scan.statusTone || 'warning'}`}>
                      {isHealthy ? (
                        <CheckCircle2 size={14} aria-hidden="true" />
                      ) : (
                        <HelpCircle size={14} aria-hidden="true" />
                      )}
                      {scan.confidence !== null && scan.confidence !== undefined
                        ? `${scan.confidence}%`
                        : ''}
                    </span>

                    {scan.isDemo && (
                      <span className="history-demo-badge">
                        <FlaskConical size={13} aria-hidden="true" />
                        {t.demoTag}
                      </span>
                    )}
                  </button>

                  <div className="history-card-body">
                    <div className="history-card-topmeta">
                      <span className="history-card-date">
                        <Calendar size={14} aria-hidden="true" />
                        <time dateTime={scan.scannedAt}>{formattedDate}</time>
                      </span>
                      <span className="history-possible-pill">{t.possibleDiagnosisTag}</span>
                    </div>

                    <h2 className="history-card-title">{diagnosisTitle}</h2>

                    <p className="history-card-plant">
                      <Sprout size={15} aria-hidden="true" />
                      <span>
                        {scan.plantIdentifier || scan.plantName || t.plantNotIdentified}
                        {scan.stressFingerprint?.status === 'available'
                          ? ` · AgroSignal v${scan.stressFingerprint.featureVersion || '1.0'}`
                          : ''}
                      </span>
                    </p>

                    <div className="history-confidence-row">
                      <Sparkles size={14} aria-hidden="true" />
                      <span>
                        {t.confidencePrefix} <strong>{confidenceText}</strong>
                        {scan.confidenceLabel ? ` · ${scan.confidenceLabel}` : ''}
                      </span>
                    </div>

                    {scan.summary && <p className="history-card-summary">{scan.summary}</p>}
                  </div>

                  <div className="history-card-actions">
                    <button
                      type="button"
                      className="btn btn-secondary history-open-btn"
                      onClick={() => onSelectScan(scan.id)}
                      aria-label={t.openAria(diagnosisTitle)}
                    >
                      {t.openScanBtn}
                    </button>
                    <button
                      type="button"
                      className="btn history-delete-btn"
                      onClick={() => handleDeleteSingle(scan.id)}
                      aria-label={t.deleteAria(diagnosisTitle)}
                    >
                      <Trash2 size={15} aria-hidden="true" />
                      {t.deleteBtn}
                    </button>
                  </div>
                </article>
              );
            })}
          </div>
        )}
      </div>
    </section>
  );
}
