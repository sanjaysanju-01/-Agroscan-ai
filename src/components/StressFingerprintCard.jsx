import { useEffect, useId, useMemo, useState } from 'react';
import {
  Activity,
  AlertTriangle,
  ArrowDownRight,
  ArrowUpRight,
  GitCompare,
  Info,
  Minus,
  ShieldAlert,
  Tag,
} from 'lucide-react';
import { useLanguage } from '../i18n/LanguageContext';
import { TRANSLATIONS } from '../i18n/translations';
import {
  compareStressFingerprints,
  findComparableScans,
  normalizeStressFingerprint,
  STRESS_FEATURE_SPECS,
} from '../utils/plantStressFingerprint';
import './StressFingerprintCard.css';

function formatFeatureValue(val, format) {
  if (val === null || val === undefined || !Number.isFinite(Number(val))) {
    return null;
  }
  const num = Number(val);
  if (format === 'percent') {
    return `${(num * 100).toFixed(1)}% (${num.toFixed(3)})`;
  }
  return num.toFixed(3);
}

function formatDateCompact(iso, language = 'en') {
  if (!iso) return '';
  try {
    return new Intl.DateTimeFormat(language === 'kn' ? 'kn-IN' : 'en-US', {
      dateStyle: 'medium',
      timeStyle: 'short',
    }).format(new Date(iso));
  } catch {
    return iso;
  }
}

export default function StressFingerprintCard({
  fingerprint,
  currentScanId = '',
  initialPlantIdentifier = '',
  selectedFieldId = '',
  fields = [],
  scanHistory = [],
  onSavePlantIdentifier,
}) {
  const { language } = useLanguage();
  const t = TRANSLATIONS[language].stressFingerprint;
  const headingId = useId();
  const plantIdInputId = useId();
  const compareSelectId = useId();

  const normalized = useMemo(() => normalizeStressFingerprint(fingerprint), [fingerprint]);
  const [plantLabel, setPlantLabel] = useState(() => initialPlantIdentifier || '');
  const [savedTagNotice, setSavedTagNotice] = useState(false);

  useEffect(() => {
    setPlantLabel(initialPlantIdentifier || '');
    setSavedTagNotice(false);
  }, [initialPlantIdentifier, currentScanId]);

  const comparableScans = useMemo(
    () =>
      findComparableScans({
        currentScanId,
        plantIdentifier: plantLabel || initialPlantIdentifier,
        fieldId: selectedFieldId,
        scans: scanHistory,
      }),
    [currentScanId, plantLabel, initialPlantIdentifier, selectedFieldId, scanHistory]
  );

  const [selectedBaselineId, setSelectedBaselineId] = useState('');

  useEffect(() => {
    if (comparableScans.length === 0) {
      setSelectedBaselineId('');
    } else if (!comparableScans.some((s) => s.id === selectedBaselineId)) {
      setSelectedBaselineId(comparableScans[0].id);
    }
  }, [comparableScans, selectedBaselineId]);

  const selectedBaseline =
    comparableScans.find((s) => s.id === selectedBaselineId) || comparableScans[0] || null;

  const comparison = useMemo(() => {
    if (!normalized || normalized.status !== 'available' || !selectedBaseline) return null;
    const prevFp = selectedBaseline.stressFingerprint || selectedBaseline.analysis?.stressFingerprint;
    return compareStressFingerprints(normalized, prevFp);
  }, [normalized, selectedBaseline]);

  const lightingText =
    t.lightingLabels[normalized?.quality?.lightingStatus || 'acceptable'] ||
    normalized?.quality?.lightingStatus ||
    'acceptable';

  const handleSaveTag = (event) => {
    event.preventDefault();
    const cleaned = plantLabel.trim();
    if (onSavePlantIdentifier && currentScanId) {
      onSavePlantIdentifier(currentScanId, cleaned);
      setSavedTagNotice(true);
    }
  };

  return (
    <section className="fingerprint-card" aria-labelledby={headingId}>
      <div className="fingerprint-header">
        <div>
          <div className="fingerprint-badges">
            <span className="fingerprint-exp-badge">
              <Activity size={14} aria-hidden="true" />
              {t.experimentalBadge}
            </span>
            <span className="fingerprint-ver-badge">
              v{normalized?.featureVersion || '1.0'}
            </span>
          </div>
          <h3 id={headingId} className="fingerprint-title">
            {t.title}
          </h3>
          <p className="fingerprint-subtitle">{t.subtitle}</p>
        </div>
      </div>

      {/* Separated Photo Quality Section */}
      {normalized && (
        <div className="fingerprint-quality-strip" aria-label={t.qualityHeading}>
          <span className="fq-label">{t.qualityHeading}:</span>
          <span className={`fq-pill ${normalized.quality.leafDetected ? 'is-ok' : 'is-warn'}`}>
            {t.leafDetectedLabel}:{' '}
            {normalized.quality.leafDetected ? t.yesLabel : t.noLabel}
          </span>
          <span className="fq-pill">
            {t.blurScoreLabel}: {normalized.quality.blurScore}
          </span>
          <span
            className={`fq-pill ${
              normalized.quality.lightingStatus === 'acceptable' ? 'is-ok' : 'is-warn'
            }`}
          >
            {t.lightingLabel}: {lightingText}
          </span>
        </div>
      )}

      {/* Honest Limitations Banner */}
      <div className="fingerprint-caveat-box" role="note">
        <Info size={17} aria-hidden="true" />
        <div>
          <p>{t.conditionsCaveat}</p>
          <p className="fingerprint-validation-note">{t.validationCaveat}</p>
        </div>
      </div>

      {/* Empty, Error, or Unclear Photo State */}
      {!normalized ? (
        <div className="fingerprint-unavailable-box" role="status">
          <AlertTriangle size={18} aria-hidden="true" />
          <div>
            <strong>{t.emptyTitle}</strong>
            <p>{t.emptyBody}</p>
          </div>
        </div>
      ) : normalized.status !== 'available' ? (
        <div className="fingerprint-unavailable-box" role="status">
          <AlertTriangle size={18} aria-hidden="true" />
          <div>
            <strong>{t.unavailableTitle}</strong>
            <p>{t.unavailableReasons[normalized.reason] || t.unavailableReasons.unclear_photo}</p>
          </div>
        </div>
      ) : (
        <>
          <div className="fingerprint-metrics-grid" role="list" aria-label={t.metricsAria}>
            {STRESS_FEATURE_SPECS.map((spec) => {
              const rawVal = normalized.features[spec.key];
              const formatted = formatFeatureValue(rawVal, spec.format);
              const pct = rawVal !== null && rawVal !== undefined ? Math.round(Number(rawVal) * 100) : 0;
              const info = t.features[spec.key];

              return (
                <article key={spec.key} className="fingerprint-metric-item" role="listitem">
                  <div className="fp-metric-top">
                    <span className="fp-metric-name">{info.label}</span>
                    <span className="fp-metric-val">
                      {formatted !== null ? formatted : t.notMeasurableLabel}
                    </span>
                  </div>
                  <div
                    className="fp-bar-track"
                    role="progressbar"
                    aria-label={info.label}
                    aria-valuenow={rawVal !== null ? pct : 0}
                    aria-valuemin={0}
                    aria-valuemax={100}
                  >
                    {formatted !== null ? (
                      <div
                        className={`fp-bar-fill tone-${spec.key}`}
                        style={{ width: `${Math.max(2, Math.min(100, pct))}%` }}
                      />
                    ) : (
                      <div className="fp-bar-null" />
                    )}
                  </div>
                  <p className="fp-metric-desc">
                    {formatted !== null ? info.help : t.edgeNullReason}
                  </p>
                </article>
              );
            })}
          </div>

          {/* Plant / Field Tagging & Same-Plant Historical Comparison */}
          <div className="fingerprint-compare-shell">
            <div className="fp-compare-head">
              <div className="fp-compare-title-row">
                <GitCompare size={18} aria-hidden="true" />
                <h4>{t.compareHeading}</h4>
              </div>
              <p className="fp-compare-sub">{t.compareSubtitle}</p>
            </div>

            {onSavePlantIdentifier && (
              <form className="fp-tag-form" onSubmit={handleSaveTag}>
                <label htmlFor={plantIdInputId} className="fp-tag-label">
                  <Tag size={14} aria-hidden="true" />
                  <span>{t.plantIdLabel}</span>
                </label>
                <div className="fp-tag-row">
                  <input
                    id={plantIdInputId}
                    type="text"
                    className="fp-tag-input"
                    placeholder={t.plantIdPlaceholder}
                    value={plantLabel}
                    onChange={(e) => {
                      setPlantLabel(e.target.value);
                      setSavedTagNotice(false);
                    }}
                  />
                  {fields.length > 0 && (
                    <select
                      aria-label={t.chooseFieldIdAria}
                      className="fp-tag-select"
                      value=""
                      onChange={(e) => {
                        if (e.target.value) {
                          setPlantLabel(e.target.value);
                          setSavedTagNotice(false);
                        }
                      }}
                    >
                      <option value="">{t.pickFieldOption}</option>
                      {fields.map((f) => (
                        <option key={f.id} value={f.name}>
                          {f.name} ({f.crop})
                        </option>
                      ))}
                    </select>
                  )}
                  <button
                    type="submit"
                    className="btn btn-secondary fp-tag-btn"
                    disabled={!currentScanId || !plantLabel.trim()}
                  >
                    {t.saveTagBtn}
                  </button>
                </div>
                {savedTagNotice && <p className="fp-tag-saved">{t.tagSavedNote}</p>}
              </form>
            )}

            {comparableScans.length === 0 ? (
              <p className="fp-compare-empty">{t.noComparableBody}</p>
            ) : (
              <div className="fp-compare-active">
                <div className="fp-baseline-picker">
                  <label htmlFor={compareSelectId} className="fp-tag-label">
                    {t.compareSelectLabel}
                  </label>
                  <select
                    id={compareSelectId}
                    className="fp-tag-input"
                    value={selectedBaseline?.id || ''}
                    onChange={(e) => setSelectedBaselineId(e.target.value)}
                  >
                    {comparableScans.map((scan) => (
                      <option key={scan.id} value={scan.id}>
                        {formatDateCompact(scan.scannedAt, language)} —{' '}
                        {scan.plantIdentifier || scan.plantName || scan.fileName}
                      </option>
                    ))}
                  </select>
                </div>

                {comparison && comparison.comparable && (
                  <>
                    {!comparison.versionMatch && (
                      <p className="fp-version-warn">{t.versionMismatchNote}</p>
                    )}

                    <div className="fp-deltas-grid">
                      {comparison.deltas.map((d) => {
                        const info = t.features[d.key];
                        const dirLabel = t.directions[d.direction] || d.direction;
                        const deltaText =
                          d.delta === null
                            ? t.notMeasurableLabel
                            : `${d.delta >= 0 ? '+' : ''}${(d.delta * 100).toFixed(1)}%`;

                        return (
                          <div key={d.key} className={`fp-delta-card dir-${d.direction}`}>
                            <div className="fp-delta-top">
                              <span className="fp-delta-name">{info.label}</span>
                              <span className="fp-delta-badge">
                                {d.direction === 'increased' && (
                                  <ArrowUpRight size={14} aria-hidden="true" />
                                )}
                                {d.direction === 'decreased' && (
                                  <ArrowDownRight size={14} aria-hidden="true" />
                                )}
                                {(d.direction === 'unchanged' || d.direction === 'not_comparable') && (
                                  <Minus size={14} aria-hidden="true" />
                                )}
                                {dirLabel}
                              </span>
                            </div>
                            <div className="fp-delta-nums">
                              <span>{deltaText}</span>
                              {d.previousValue !== null && d.currentValue !== null && (
                                <span className="fp-delta-range">
                                  ({d.previousValue.toFixed(2)} → {d.currentValue.toFixed(2)})
                                </span>
                              )}
                            </div>
                          </div>
                        );
                      })}
                    </div>

                    <div className="fp-nonclaim-note" role="note">
                      <ShieldAlert size={16} aria-hidden="true" />
                      <p>{t.compareCaution}</p>
                    </div>
                  </>
                )}
              </div>
            )}
          </div>
        </>
      )}
    </section>
  );
}
