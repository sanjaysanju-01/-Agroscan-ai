import { ArrowRight, CheckCircle2, Leaf } from 'lucide-react';
import { useLanguage } from '../i18n/LanguageContext';
import { TRANSLATIONS } from '../i18n/translations';
import './Hero.css';

export default function Hero({ onCheckPlantClick, onNavigate }) {
  const { language } = useLanguage();
  const t = TRANSLATIONS[language].hero;
  const tNav = TRANSLATIONS[language].nav;

  const handleQuickJump = (event, view, hashTarget) => {
    if (onNavigate) {
      event.preventDefault();
      onNavigate(view, hashTarget);
    }
  };

  return (
    <section id="top" className="hero-section">
      <div className="hero-media-layer" aria-hidden="true">
        <img src="/images/hero-soil-seedling.jpg" alt="" className="hero-bg-image" />
        <div className="hero-scrim" />
      </div>

      <div className="container hero-stage animate-in">
        <div className="hero-brand-lockup">
          <span className="hero-brand-icon" aria-hidden="true">
            <Leaf size={22} strokeWidth={2.2} />
          </span>
          <span className="hero-brand-name">{t.brandTitle}</span>
        </div>

        <p className="hero-tagline">{t.tagline}</p>

        <nav className="hero-restrained-nav" aria-label={t.eyebrow}>
          <a href="#scanner" onClick={(e) => handleQuickJump(e, 'home', 'scanner')}>
            {tNav.scanner}
          </a>
          <span className="hero-nav-sep" aria-hidden="true">
            ·
          </span>
          <a href="#field-tracker" onClick={(e) => handleQuickJump(e, 'field-tracker', 'field-tracker')}>
            {tNav.fieldTracker}
          </a>
          <span className="hero-nav-sep" aria-hidden="true">
            ·
          </span>
          <a href="#history" onClick={(e) => handleQuickJump(e, 'history', 'history')}>
            {tNav.history}
          </a>
          <span className="hero-nav-sep" aria-hidden="true">
            ·
          </span>
          <a href="#voice-assistant" onClick={(e) => handleQuickJump(e, 'home', 'voice-assistant')}>
            {tNav.voiceAssistant}
          </a>
        </nav>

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
          <a href="#how-it-works" className="btn hero-secondary-btn">
            {t.secondaryBtn}
          </a>
        </div>

        <ul className="hero-highlights" aria-label={t.eyebrow}>
          {t.highlights.map((item) => (
            <li key={item}>
              <CheckCircle2 size={16} aria-hidden="true" />
              <span>{item}</span>
            </li>
          ))}
        </ul>
      </div>

      <div className="hero-wave-transition" aria-hidden="true">
        <svg viewBox="0 0 1440 76" preserveAspectRatio="none">
          <path d="M0,38 C180,68 340,12 520,34 C720,58 920,10 1140,36 C1280,52 1380,24 1440,32 L1440,76 L0,76 Z" />
        </svg>
      </div>
    </section>
  );
}
