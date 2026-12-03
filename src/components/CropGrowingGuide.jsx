import { useEffect, useId, useMemo, useState } from 'react';
import {
  AlertTriangle,
  Camera,
  CheckCircle2,
  Database,
  Droplets,
  Info,
  MapPin,
  ScanLine,
  Search,
  ShieldCheck,
  Sprout,
  Sun,
} from 'lucide-react';
import { useLanguage } from '../i18n/LanguageContext';
import { TRANSLATIONS } from '../i18n/translations';
import {
  buildCropGuideDetails,
  getAllCropGuides,
  getLocalizedCropName,
  searchCropGuides,
} from '../utils/cropGuideBuilder';
import './CropGrowingGuide.css';

export default function CropGrowingGuide({
  initialCropId = '',
  onScanCrop,
  onOpenSoilChecker,
  guideRef,
}) {
  const { language } = useLanguage();
  const t = TRANSLATIONS[language].cropGuide;

  const allCrops = useMemo(() => getAllCropGuides(), []);
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedCropId, setSelectedCropId] = useState(() => initialCropId || 'tomato');
  const [locationInput, setLocationInput] = useState('');
  const [environment, setEnvironment] = useState('');

  const headingId = useId();

  useEffect(() => {
    if (initialCropId) {
      setSelectedCropId(initialCropId);
      setSearchQuery('');
    }
  }, [initialCropId]);

  const filteredCrops = useMemo(
    () => searchCropGuides(searchQuery, language),
    [searchQuery, language]
  );

  const selectedCrop = useMemo(() => {
    if (filteredCrops.length === 0) return null;
    return (
      filteredCrops.find((c) => c.id === selectedCropId) ||
      (searchQuery.trim() ? filteredCrops[0] : allCrops.find((c) => c.id === selectedCropId)) ||
      filteredCrops[0]
    );
  }, [filteredCrops, selectedCropId, searchQuery, allCrops]);

  const guide = useMemo(
    () =>
      buildCropGuideDetails({
        crop: selectedCrop,
        location: locationInput,
        environment,
        language,
      }),
    [selectedCrop, locationInput, environment, language]
  );

  return (
    <section
      id="crop-guide"
      ref={guideRef}
      tabIndex={-1}
      className="section crop-guide-section animate-in"
      aria-labelledby={headingId}
    >
      <div className="container">
        <div className="section-header crop-guide-header">
          <span className="section-eyebrow">
            <span className="eyebrow-dot" aria-hidden="true" />
            {t.eyebrow}
          </span>
          <h1 id={headingId} className="section-title">
            {t.title}
          </h1>
          <p className="section-subtitle">{t.subtitle}</p>
        </div>

        <div className="guide-disclaimer-banner" role="note">
          <AlertTriangle size={18} aria-hidden="true" />
          <p>{t.generalNotice}</p>
        </div>

        <div className="guide-picker-shell">
          <div className="guide-picker-top">
            <div className="guide-search-wrap">
              <label htmlFor="crop-guide-search" className="sr-only">
                {t.searchLabel}
              </label>
              <Search size={17} className="guide-search-icon" aria-hidden="true" />
              <input
                id="crop-guide-search"
                type="search"
                className="guide-search-input"
                placeholder={t.searchPlaceholder}
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
              />
            </div>

            <span className="guide-count-pill">
              <Sprout size={15} aria-hidden="true" />
              {t.cropCountLabel(filteredCrops.length, allCrops.length)}
            </span>
          </div>

          {filteredCrops.length > 0 ? (
            <div className="crop-chips-grid" role="group" aria-label={t.title}>
              {filteredCrops.map((crop) => {
                const isSelected = selectedCrop?.id === crop.id;
                return (
                  <button
                    key={crop.id}
                    type="button"
                    className={`crop-chip ${isSelected ? 'is-selected' : ''}`}
                    aria-pressed={isSelected}
                    onClick={() => setSelectedCropId(crop.id)}
                  >
                    {getLocalizedCropName(crop.name, language)}
                  </button>
                );
              })}
            </div>
          ) : (
            <div className="guide-empty-card" role="status">
              <Info size={26} aria-hidden="true" />
              <h2 className="guide-empty-title">{t.emptySearchTitle}</h2>
              <p className="guide-empty-copy">{t.emptySearchBody(searchQuery)}</p>
              <div className="guide-empty-actions">
                <button
                  type="button"
                  className="btn btn-secondary"
                  onClick={() => setSearchQuery('')}
                >
                  {t.resetSearchBtn}
                </button>
                <button
                  type="button"
                  className="btn btn-primary"
                  onClick={() => onScanCrop?.(searchQuery.trim())}
                >
                  <ScanLine size={16} aria-hidden="true" />
                  {t.scanCropBtn}
                </button>
              </div>
            </div>
          )}
        </div>

        {guide && (
          <div className="guide-detail-shell">
            <div className="guide-detail-top">
              <div>
                <span className="guide-general-pill">{t.generalNotesBadge}</span>
                <h2 className="guide-crop-title">{guide.localizedName}</h2>
                <p className="guide-scanner-note">{guide.scannerCoverageNote}</p>
              </div>

              <div className="guide-quick-links">
                <button
                  type="button"
                  className="btn btn-primary"
                  onClick={() => onScanCrop?.(guide.name)}
                >
                  <ScanLine size={17} aria-hidden="true" />
                  {t.scanCropBtn}
                </button>
                <button
                  type="button"
                  className="btn btn-secondary"
                  onClick={() => onOpenSoilChecker?.(guide.name)}
                >
                  <Droplets size={17} aria-hidden="true" />
                  {t.checkSoilBtn}
                </button>
              </div>
            </div>

            {/* Optional Location & Growing Environment */}
            <div className="guide-context-card">
              <div className="guide-context-head">
                <MapPin size={18} aria-hidden="true" />
                <div>
                  <h3 className="guide-subcard-title">{t.contextHeading}</h3>
                  <p className="guide-subcard-copy">{t.contextSubheading}</p>
                </div>
              </div>

              <div className="guide-context-controls">
                <div className="guide-field">
                  <label htmlFor="guide-location-input" className="guide-field-label">
                    {t.locationLabel}
                  </label>
                  <input
                    id="guide-location-input"
                    type="text"
                    className="guide-field-input"
                    placeholder={t.locationPlaceholder}
                    value={locationInput}
                    onChange={(e) => setLocationInput(e.target.value)}
                  />
                </div>

                <div className="guide-field">
                  <span className="guide-field-label">{t.environmentLabel}</span>
                  <div className="guide-env-chips" role="group" aria-label={t.environmentLabel}>
                    {t.environmentOptions.map((opt) => (
                      <button
                        key={opt.id || 'any'}
                        type="button"
                        className={`guide-env-chip ${environment === opt.id ? 'is-active' : ''}`}
                        aria-pressed={environment === opt.id}
                        onClick={() => setEnvironment(opt.id)}
                      >
                        {opt.label}
                      </button>
                    ))}
                  </div>
                </div>
              </div>

              {guide.environmentNotes.length > 0 && (
                <ul className="guide-env-notes" aria-live="polite">
                  {guide.environmentNotes.map((note) => (
                    <li key={note}>
                      <CheckCircle2 size={16} aria-hidden="true" />
                      <span>{note}</span>
                    </li>
                  ))}
                </ul>
              )}
            </div>

            {/* 1. Growing conditions & care tips */}
            <article className="guide-section-card">
              <div className="guide-section-head">
                <span className="guide-icon-tile" aria-hidden="true">
                  <Sun size={19} />
                </span>
                <h3 className="guide-section-heading">{t.conditionsTitle}</h3>
              </div>

              <ul className="guide-bullet-list">
                {guide.careTips.map((tip) => (
                  <li key={tip}>
                    <CheckCircle2 size={17} aria-hidden="true" />
                    <span>{tip}</span>
                  </li>
                ))}
              </ul>

              <div className="guide-baseline-box">
                <p className="guide-baseline-caption">
                  {t.baselineNote(guide.soilTotalRows, guide.sources.soilHealth)}
                </p>
                <div className="guide-baseline-grid">
                  <div>
                    <span>{t.baselineLabels.temp}</span>
                    <strong>
                      {guide.environmentalBaseline.ambientTemp.min}–
                      {guide.environmentalBaseline.ambientTemp.max} °C
                    </strong>
                  </div>
                  <div>
                    <span>{t.baselineLabels.humidity}</span>
                    <strong>
                      {guide.environmentalBaseline.humidity.min}–
                      {guide.environmentalBaseline.humidity.max}%
                    </strong>
                  </div>
                  <div>
                    <span>{t.baselineLabels.moisture}</span>
                    <strong>
                      {guide.environmentalBaseline.moisture.avg}% (
                      {guide.environmentalBaseline.moisture.min}–
                      {guide.environmentalBaseline.moisture.max}%)
                    </strong>
                  </div>
                  <div>
                    <span>{t.baselineLabels.ph}</span>
                    <strong>
                      {guide.environmentalBaseline.ph.min}–{guide.environmentalBaseline.ph.max}
                    </strong>
                  </div>
                </div>
              </div>
            </article>

            {/* 2. Common visible problems & prevention advice */}
            <article className="guide-section-card">
              <div className="guide-section-head">
                <span className="guide-icon-tile" aria-hidden="true">
                  <ShieldCheck size={19} />
                </span>
                <div>
                  <h3 className="guide-section-heading">{t.problemsTitle}</h3>
                  <p className="guide-section-note">{t.problemsNote}</p>
                </div>
              </div>

              <div className="guide-problems-grid">
                {guide.problems.map((problem) => (
                  <div key={problem.diseaseName} className="guide-problem-card">
                    <div className="guide-problem-top">
                      <span className="disease-category">{problem.localizedCategory}</span>
                      <span className="guide-parts-pill">
                        {t.affectedPartsLabel} {problem.localizedParts.join(', ')}
                      </span>
                    </div>
                    <h4 className="guide-problem-title">{problem.diseaseName}</h4>
                    <p className="guide-problem-line">
                      <strong>{t.symptomsLabel}</strong> {problem.symptoms}
                    </p>
                    <p className="guide-problem-line">
                      <strong>{t.bioControlLabel}</strong> {problem.biologicalControl}
                    </p>
                    <p className="guide-problem-line">
                      <strong>{t.preventionLabel}</strong> {problem.preventionMethod}
                    </p>
                    {problem.advisoryNote && (
                      <p className="guide-problem-advisory">
                        <strong>{t.advisoryLabel}</strong> {problem.advisoryNote}
                      </p>
                    )}
                  </div>
                ))}
              </div>
            </article>

            <div className="guide-two-col">
              {/* 3. Useful soil details */}
              <article className="guide-section-card">
                <div className="guide-section-head">
                  <span className="guide-icon-tile" aria-hidden="true">
                    <Droplets size={19} />
                  </span>
                  <h3 className="guide-section-heading">{t.soilTitle}</h3>
                </div>

                <ul className="guide-bullet-list">
                  {guide.soilChecks.map((item) => (
                    <li key={item}>
                      <CheckCircle2 size={17} aria-hidden="true" />
                      <span>{item}</span>
                    </li>
                  ))}
                </ul>

                <div className="guide-card-footer">
                  <button
                    type="button"
                    className="btn btn-secondary"
                    onClick={() => onOpenSoilChecker?.(guide.name)}
                  >
                    <Droplets size={16} aria-hidden="true" />
                    {t.checkSoilBtn}
                  </button>
                </div>
              </article>

              {/* 4. When to monitor & what symptoms to photograph */}
              <article className="guide-section-card">
                <div className="guide-section-head">
                  <span className="guide-icon-tile" aria-hidden="true">
                    <Camera size={19} />
                  </span>
                  <h3 className="guide-section-heading">{t.monitoringTitle}</h3>
                </div>

                <div className="guide-monitor-block">
                  <h4>{t.whenToCheckLabel}</h4>
                  <p>{guide.monitoring.whenToMonitor}</p>
                </div>

                <div className="guide-monitor-block">
                  <h4>{t.whatToPhotoLabel}</h4>
                  <ul className="guide-bullet-list">
                    {guide.monitoring.whatToPhoto?.map((item) => (
                      <li key={item}>
                        <CheckCircle2 size={17} aria-hidden="true" />
                        <span>{item}</span>
                      </li>
                    )) ||
                      guide.monitoring.whatToPhotograph.map((item) => (
                        <li key={item}>
                          <CheckCircle2 size={17} aria-hidden="true" />
                          <span>{item}</span>
                        </li>
                      ))}
                  </ul>
                </div>

                <div className="guide-card-footer">
                  <button
                    type="button"
                    className="btn btn-primary"
                    onClick={() => onScanCrop?.(guide.name)}
                  >
                    <ScanLine size={16} aria-hidden="true" />
                    {t.scanCropBtn}
                  </button>
                </div>
              </article>
            </div>

            {/* Verified Source Attribution */}
            <div className="guide-sources-box" role="note" aria-label={t.sourcesTitle}>
              <Database size={16} aria-hidden="true" />
              <div>
                <strong>{t.sourcesTitle}:</strong>{' '}
                <code>{guide.sources.cropLibrary}</code> · <code>{guide.sources.soilHealth}</code> ·{' '}
                <code>{guide.sources.leafTaxonomy}</code>
              </div>
            </div>
          </div>
        )}
      </div>
    </section>
  );
}
