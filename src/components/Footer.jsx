import { Leaf } from 'lucide-react';
import { useLanguage } from '../i18n/LanguageContext';
import { TRANSLATIONS } from '../i18n/translations';
import './Footer.css';

export default function Footer() {
  const { language } = useLanguage();
  const tNav = TRANSLATIONS[language].nav;
  const tFooter = TRANSLATIONS[language].footer;

  return (
    <footer className="site-footer">
      <div className="container footer-inner">
        <div className="footer-brand-col">
          <a href="#top" className="footer-brand">
            <span className="footer-brand-mark" aria-hidden="true">
              <Leaf size={18} />
            </span>
            <span>PlantCare AI</span>
          </a>
          <p className="footer-tagline">{tFooter.tagline}</p>
        </div>

        <nav className="footer-links" aria-label="Footer navigation">
          <a href="#scanner">{tNav.scanner}</a>
          <a href="#voice-assistant">{tNav.voiceAssistant}</a>
          <a href="#how-it-works">{tNav.howItWorks}</a>
          <a href="#learn">{tNav.learn}</a>
        </nav>

        <p className="footer-disclaimer">{tFooter.disclaimer}</p>
      </div>
    </footer>
  );
}
