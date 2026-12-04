import { ArrowRight, Camera, History } from 'lucide-react';
import { useLanguage } from '../i18n/LanguageContext';
import { TRANSLATIONS } from '../i18n/translations';
import './FeatureShowcase.css';

const FEATURE_ICONS = {
  scanner: Camera,
  history: History,
};

export default function FeatureShowcase({ onNavigate }) {
  const { language } = useLanguage();
  const t = TRANSLATIONS[language].features;

  return (
    <section className="section showcase-section" aria-labelledby="showcase-heading">
      <div className="container">
        <div className="showcase-header">
          <span className="section-eyebrow">
            <span className="eyebrow-dot" aria-hidden="true" />
            {t.eyebrow}
          </span>
          <h2 id="showcase-heading" className="section-heading">
            {t.title}
          </h2>
          <p className="section-subtitle">{t.subtitle}</p>
        </div>

        <div className="showcase-grid">
          {t.items.map((item) => {
            const Icon = FEATURE_ICONS[item.id] || Camera;
            return (
              <button
                key={item.id}
                type="button"
                className="showcase-card"
                onClick={() => onNavigate?.(item.view, item.hash)}
              >
                <div className="showcase-medallion">
                  <img src={item.image} alt={item.imageAlt} className="showcase-thumb" />
                  <span className="showcase-icon-badge" aria-hidden="true">
                    <Icon size={16} />
                  </span>
                </div>

                <div className="showcase-body">
                  <h3 className="showcase-card-title">{item.title}</h3>
                  <p className="showcase-card-desc">{item.description}</p>
                  <span className="showcase-card-cta">
                    <span>{t.openAction}</span>
                    <ArrowRight size={15} aria-hidden="true" />
                  </span>
                </div>
              </button>
            );
          })}
        </div>
      </div>
    </section>
  );
}
