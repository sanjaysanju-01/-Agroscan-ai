import { ArrowRight, CheckCircle2, Sparkles } from 'lucide-react';
import { useLanguage } from '../i18n/LanguageContext';
import { TRANSLATIONS } from '../i18n/translations';
import './Hero.css';

export default function Hero({ onCheckPlantClick }) {
  const { language } = useLanguage();
  const t = TRANSLATIONS[language].hero;

  return (
    <section id="top" className="hero-section">
      <div className="container hero-grid">
        <div className="hero-content animate-in">
          <span className="section-eyebrow">
            <span className="eyebrow-dot" aria-hidden="true" />
            {t.eyebrow}
          </span>

          <h1 className="hero-title">{t.title}</h1>

          <p className="hero-description">{t.description}</p>

          <div className="hero-actions">
            <a
              href="#scanner"
              className="btn btn-primary hero-primary-btn"
              onClick={onCheckPlantClick}
            >
              {t.primaryBtn}
              <ArrowRight size={18} aria-hidden="true" />
            </a>
            <a href="#how-it-works" className="btn btn-secondary">
              {t.secondaryBtn}
            </a>
          </div>

          <ul className="hero-highlights" aria-label={t.eyebrow}>
            {t.highlights.map((item) => (
              <li key={item}>
                <CheckCircle2 size={17} aria-hidden="true" />
                <span>{item}</span>
              </li>
            ))}
          </ul>
        </div>

        <div className="hero-visual animate-in">
          <div className="hero-image-frame">
            <img src="/images/hero-plant.jpg" alt={t.imageAlt} className="hero-image" />
            <div className="hero-floating-card" aria-hidden="true">
              <div className="floating-icon">
                <Sparkles size={18} />
              </div>
              <div>
                <p className="floating-title">{t.floatingTitle}</p>
                <p className="floating-subtitle">{t.floatingSubtitle}</p>
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
