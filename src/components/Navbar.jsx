import { useState } from 'react';
import { Globe, Leaf, Menu, X } from 'lucide-react';
import { useLanguage } from '../i18n/LanguageContext';
import { TRANSLATIONS } from '../i18n/translations';
import './Navbar.css';

export default function Navbar() {
  const [menuOpen, setMenuOpen] = useState(false);
  const { language, setLanguage } = useLanguage();
  const t = TRANSLATIONS[language].nav;

  const closeMenu = () => setMenuOpen(false);

  const renderLanguageToggle = (compact = false) => (
    <div
      className={`lang-switcher ${compact ? 'is-compact' : ''}`}
      role="group"
      aria-label={t.languageLabel}
    >
      <Globe size={15} className="lang-icon" aria-hidden="true" />
      <button
        type="button"
        className={`lang-btn ${language === 'en' ? 'is-active' : ''}`}
        aria-pressed={language === 'en'}
        onClick={() => setLanguage('en')}
      >
        English
      </button>
      <button
        type="button"
        className={`lang-btn ${language === 'kn' ? 'is-active' : ''}`}
        aria-pressed={language === 'kn'}
        lang="kn"
        onClick={() => setLanguage('kn')}
      >
        ಕನ್ನಡ
      </button>
    </div>
  );

  return (
    <header className="site-header">
      <div className="container nav-inner">
        <a href="#top" className="brand-link" aria-label="PlantCare AI home">
          <span className="brand-mark" aria-hidden="true">
            <Leaf size={20} strokeWidth={2.2} />
          </span>
          <span className="brand-text">
            PlantCare <span className="brand-accent">AI</span>
          </span>
        </a>

        <nav className="nav-desktop" aria-label="Primary navigation">
          <a href="#scanner" className="nav-link">
            {t.scanner}
          </a>
          <a href="#voice-assistant" className="nav-link">
            {t.voiceAssistant}
          </a>
          <a href="#how-it-works" className="nav-link">
            {t.howItWorks}
          </a>
          <a href="#learn" className="nav-link">
            {t.learn}
          </a>
          {renderLanguageToggle()}
          <a href="#scanner" className="btn btn-primary nav-cta">
            {t.cta}
          </a>
        </nav>

        <div className="nav-mobile-actions">
          {renderLanguageToggle(true)}
          <button
            type="button"
            className="nav-toggle"
            aria-expanded={menuOpen}
            aria-controls="mobile-nav"
            aria-label={menuOpen ? t.closeMenu : t.openMenu}
            onClick={() => setMenuOpen((prev) => !prev)}
          >
            {menuOpen ? <X size={22} /> : <Menu size={22} />}
          </button>
        </div>
      </div>

      {menuOpen && (
        <nav id="mobile-nav" className="nav-mobile" aria-label="Mobile navigation">
          <div className="container nav-mobile-inner">
            <a href="#scanner" className="nav-mobile-link" onClick={closeMenu}>
              {t.scanner}
            </a>
            <a href="#voice-assistant" className="nav-mobile-link" onClick={closeMenu}>
              {t.voiceAssistant}
            </a>
            <a href="#how-it-works" className="nav-mobile-link" onClick={closeMenu}>
              {t.howItWorks}
            </a>
            <a href="#learn" className="nav-mobile-link" onClick={closeMenu}>
              {t.learn}
            </a>
            <a href="#scanner" className="btn btn-primary nav-mobile-cta" onClick={closeMenu}>
              {t.cta}
            </a>
          </div>
        </nav>
      )}
    </header>
  );
}
