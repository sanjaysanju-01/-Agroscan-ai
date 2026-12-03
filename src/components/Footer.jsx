import { Leaf } from 'lucide-react';
import { useLanguage } from '../i18n/LanguageContext';
import { TRANSLATIONS } from '../i18n/translations';
import './Footer.css';

export default function Footer({ onNavigate }) {
  const { language } = useLanguage();
  const tNav = TRANSLATIONS[language].nav;
  const tFooter = TRANSLATIONS[language].footer;

  const handleLinkClick = (event, view, hashTarget) => {
    if (onNavigate) {
      event.preventDefault();
      onNavigate(view, hashTarget);
    }
  };

  return (
    <footer className="site-footer">
      <div className="container footer-inner">
        <div className="footer-brand-col">
          <a
            href="#top"
            className="footer-brand"
            onClick={(e) => handleLinkClick(e, 'home', 'top')}
          >
            <span className="footer-brand-mark" aria-hidden="true">
              <Leaf size={18} />
            </span>
            <span>PlantCare AI</span>
          </a>
          <p className="footer-tagline">{tFooter.tagline}</p>
        </div>

        <nav className="footer-links" aria-label="Footer navigation">
          <a href="#scanner" onClick={(e) => handleLinkClick(e, 'home', 'scanner')}>
            {tNav.scanner}
          </a>
          <a href="#crop-guide" onClick={(e) => handleLinkClick(e, 'crop-guide', 'crop-guide')}>
            {tNav.cropGuide}
          </a>
          <a href="#soil-scanner" onClick={(e) => handleLinkClick(e, 'soil-scanner', 'soil-scanner')}>
            {tNav.soilScanner}
          </a>
          <a href="#history" onClick={(e) => handleLinkClick(e, 'history', 'history')}>
            {tNav.history}
          </a>
          <a href="#voice-assistant" onClick={(e) => handleLinkClick(e, 'home', 'voice-assistant')}>
            {tNav.voiceAssistant}
          </a>
          <a href="#how-it-works" onClick={(e) => handleLinkClick(e, 'home', 'how-it-works')}>
            {tNav.howItWorks}
          </a>
          <a href="#learn" onClick={(e) => handleLinkClick(e, 'home', 'learn')}>
            {tNav.learn}
          </a>
        </nav>

        <p className="footer-disclaimer">{tFooter.disclaimer}</p>
      </div>
    </footer>
  );
}
