import { useEffect, useState } from 'react';
import { CheckCircle2, Database, Droplets, Eye, Search, Sprout, Wind } from 'lucide-react';
import { useLanguage } from '../i18n/LanguageContext';
import { TRANSLATIONS } from '../i18n/translations';
import { fetchKnowledgeRecords } from '../utils/apiClient';
import {
  evaluateSoilQuickCheck,
  getLocalizedCropName,
  getSoilDatasetSummary,
} from '../utils/cropGuideBuilder';
import './LearnSection.css';

const TIP_ICONS = {
  droplets: Droplets,
  wind: Wind,
  search: Search,
};

export default function LearnSection({
  soilCropContext = '',
  onOpenCropGuide,
}) {
  const { language } = useLanguage();
  const t = TRANSLATIONS[language].learn;
  const tSoil = t.soilChecker;

  const [query, setQuery] = useState('');
  const [soilMoisture, setSoilMoisture] = useState('');
  const [soilPh, setSoilPh] = useState('');
  const [soilDrainage, setSoilDrainage] = useState('');
  const [kbState, setKbState] = useState({
    loaded: false,
    stats: null,
    records: [],
    error: '',
  });

  const soilDataset = getSoilDatasetSummary();
  const soilFindings = evaluateSoilQuickCheck({
    moisture: soilMoisture,
    ph: soilPh,
    drainage: soilDrainage,
    language,
  });

  useEffect(() => {
    let active = true;
    const timer = setTimeout(() => {
      fetchKnowledgeRecords(query)
        .then((data) => {
          if (active) {
            setKbState({
              loaded: Boolean(data.loaded),
              stats: data.stats || null,
              records: Array.isArray(data.records) ? data.records.slice(0, 6) : [],
              error: '',
            });
          }
        })
        .catch(() => {
          if (active) {
            setKbState((prev) => ({ ...prev, error: 'Reference search unavailable.' }));
          }
        });
    }, 180);

    return () => {
      active = false;
      clearTimeout(timer);
    };
  }, [query]);

  return (
    <section id="learn" className="section learn-section">
      <div className="container">
        <div className="section-header">
          <span className="section-eyebrow">
            <span className="eyebrow-dot" aria-hidden="true" />
            {t.eyebrow}
          </span>
          <h2 className="section-title">{t.title}</h2>
          <p className="section-subtitle">{t.subtitle}</p>
        </div>

        <div className="tips-grid" aria-label={t.eyebrow}>
          {t.tips.map((tip) => {
            const Icon = TIP_ICONS[tip.icon] || Eye;
            return (
              <article key={tip.id} className="tip-card">
                <div className="tip-icon" aria-hidden="true">
                  <Icon size={22} />
                </div>
                <h3 className="tip-title">{tip.title}</h3>
                <p className="tip-summary">{tip.summary}</p>
                <p className="tip-action">
                  <strong>{t.tryThis}</strong> {tip.action}
                </p>
              </article>
            );
          })}
        </div>

        <div className="diseases-block">
          <div className="diseases-heading-row">
            <div>
              <h3 className="diseases-title">{t.diseasesTitle}</h3>
              <p className="diseases-subtitle">{t.diseasesSubtitle}</p>
            </div>
          </div>

          <div className="diseases-grid">
            {t.diseases.map((disease) => (
              <article key={disease.id} className="disease-card">
                <div className="disease-card-top">
                  <span className="disease-category">{disease.category}</span>
                  <h4 className="disease-name">{disease.name}</h4>
                  <p className="disease-plants">
                    {t.seenOn} {disease.plants}
                  </p>
                </div>

                <dl className="disease-details">
                  <div>
                    <dt>{t.lookFor}</dt>
                    <dd>{disease.signs}</dd>
                  </div>
                  <div>
                    <dt>{t.firstStep}</dt>
                    <dd>{disease.nextStep}</dd>
                  </div>
                </dl>

                <p className="disease-note">{disease.riskNote}</p>
              </article>
            ))}
          </div>
        </div>

        <div id="soil-checker" className="soil-checker-block">
          <div className="soil-checker-header">
            <div>
              <span className="kaggle-library-badge">
                <Droplets size={14} aria-hidden="true" />
                {tSoil.badge}
              </span>
              <h3 className="diseases-title">{tSoil.title}</h3>
              <p className="diseases-subtitle">{tSoil.subtitle}</p>
              <p className="soil-source-note">
                {tSoil.sourcePrefix} <code>{soilDataset.source}</code> ({soilDataset.totalRows})
              </p>
            </div>

            {onOpenCropGuide && (
              <button
                type="button"
                className="btn btn-secondary"
                onClick={() => onOpenCropGuide(soilCropContext)}
              >
                <Sprout size={16} aria-hidden="true" />
                {tSoil.openCropGuideBtn}
              </button>
            )}
          </div>

          {soilCropContext && (
            <p className="soil-crop-context-pill">
              <Sprout size={15} aria-hidden="true" />
              {tSoil.cropContextTag(getLocalizedCropName(soilCropContext, language))}
            </p>
          )}

          <div className="soil-inputs-grid">
            <div className="soil-field">
              <label htmlFor="soil-moisture-input" className="soil-field-label">
                {tSoil.moistureLabel}
              </label>
              <input
                id="soil-moisture-input"
                type="number"
                min="0"
                max="100"
                step="0.5"
                className="soil-field-input"
                placeholder={tSoil.moisturePlaceholder}
                value={soilMoisture}
                onChange={(e) => setSoilMoisture(e.target.value)}
              />
            </div>

            <div className="soil-field">
              <label htmlFor="soil-ph-input" className="soil-field-label">
                {tSoil.phLabel}
              </label>
              <input
                id="soil-ph-input"
                type="number"
                min="3"
                max="10"
                step="0.1"
                className="soil-field-input"
                placeholder={tSoil.phPlaceholder}
                value={soilPh}
                onChange={(e) => setSoilPh(e.target.value)}
              />
            </div>

            <div className="soil-field soil-field-wide">
              <span className="soil-field-label">{tSoil.drainageLabel}</span>
              <div className="soil-drainage-chips" role="group" aria-label={tSoil.drainageLabel}>
                {tSoil.drainageOptions.map((opt) => (
                  <button
                    key={opt.id || 'skip'}
                    type="button"
                    className={`soil-chip ${soilDrainage === opt.id ? 'is-active' : ''}`}
                    aria-pressed={soilDrainage === opt.id}
                    onClick={() => setSoilDrainage(opt.id)}
                  >
                    {opt.label}
                  </button>
                ))}
              </div>
            </div>
          </div>

          {soilFindings.length > 0 ? (
            <ul className="soil-findings-list" aria-live="polite">
              {soilFindings.map((item) => (
                <li key={item}>
                  <CheckCircle2 size={16} aria-hidden="true" />
                  <span>{item}</span>
                </li>
              ))}
            </ul>
          ) : (
            <p className="kb-empty-note">{tSoil.emptyPrompt}</p>
          )}
        </div>

        {kbState.loaded && (
          <div className="kaggle-library-block">
            <div className="kaggle-library-header">
              <div>
                <span className="kaggle-library-badge">
                  <Database size={14} aria-hidden="true" />
                  {t.kaggleBadge(
                    kbState.stats?.diseaseRecordCount || 0,
                    kbState.stats?.cropCount || 0
                  )}
                </span>
                <h3 className="diseases-title">{t.kbTitle}</h3>
                <p className="diseases-subtitle">{t.kbSubtitle}</p>
              </div>

              <div className="kb-search-wrap">
                <label htmlFor="kb-search-input" className="sr-only">
                  {t.kbSearchPlaceholder}
                </label>
                <Search size={17} className="kb-search-icon" aria-hidden="true" />
                <input
                  id="kb-search-input"
                  type="search"
                  className="kb-search-input"
                  placeholder={t.kbSearchPlaceholder}
                  value={query}
                  onChange={(e) => setQuery(e.target.value)}
                />
              </div>
            </div>

            {kbState.records.length > 0 ? (
              <div className="kb-records-grid">
                {kbState.records.map((rec) => (
                  <article key={`${rec.cropType}-${rec.diseaseName}`} className="kb-record-card">
                    <div className="kb-record-top">
                      <span className="disease-category">{rec.diseaseCategory}</span>
                      <span className="kb-crop-pill">{rec.cropType}</span>
                    </div>
                    <h4 className="kb-record-title">{rec.diseaseName}</h4>
                    <p className="kb-record-line">
                      <strong>{t.kbSymptoms}</strong> {rec.symptoms}
                    </p>
                    <p className="kb-record-line">
                      <strong>{t.kbBio}</strong> {rec.biologicalControl}
                    </p>
                    <p className="kb-record-line">
                      <strong>{t.kbPrevention}</strong> {rec.preventionMethod}
                    </p>
                  </article>
                ))}
              </div>
            ) : (
              <p className="kb-empty-note">{t.kbEmpty(query)}</p>
            )}
          </div>
        )}
      </div>
    </section>
  );
}
