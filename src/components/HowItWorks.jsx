import { Camera, ClipboardList, ScanSearch } from 'lucide-react';
import { useLanguage } from '../i18n/LanguageContext';
import { TRANSLATIONS } from '../i18n/translations';
import './HowItWorks.css';

const STEP_ICONS = [Camera, ScanSearch, ClipboardList];

export default function HowItWorks() {
  const { language } = useLanguage();
  const t = TRANSLATIONS[language].howItWorks;

  return (
    <section id="how-it-works" className="section how-section">
      <div className="container">
        <div className="section-header">
          <span className="section-eyebrow">
            <span className="eyebrow-dot" aria-hidden="true" />
            {t.eyebrow}
          </span>
          <h2 className="section-title">{t.title}</h2>
          <p className="section-subtitle">{t.subtitle}</p>
        </div>

        <ol className="steps-grid">
          {t.steps.map(({ number, title, description, tip }, index) => {
            const Icon = STEP_ICONS[index] || Camera;
            return (
              <li key={number} className="step-card">
                <div className="step-top">
                  <span className="step-icon" aria-hidden="true">
                    <Icon size={22} strokeWidth={2} />
                  </span>
                  <span className="step-number">
                    {t.stepPrefix} {number}
                  </span>
                </div>
                <h3 className="step-title">{title}</h3>
                <p className="step-description">{description}</p>
                <p className="step-tip">{tip}</p>
              </li>
            );
          })}
        </ol>
      </div>
    </section>
  );
}
