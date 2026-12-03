import { useState } from 'react';
import { BookOpen, Droplets, Globe, History, Leaf, Menu, X } from 'lucide-react';
import { useLanguage } from '../i18n/LanguageContext';
import { TRANSLATIONS } from '../i18n/translations';
import './Navbar.css';

export default function Navbar({
  activeView = 'home',
  historyCount = 0,
  onNavigate,
}) {
  const [menuOpen, setMenuOpen] = useState(false);
  const { language, setLanguage } = useLanguage();
  const t = TRANSLATIONS[language].nav;

  const closeMenu = () => setMenuOpen(false);

  const handleLinkClick = (event, view, hashTarget) => {
    closeMenu();
    if (onNavigate) {
      event.preventDefault();
      onNavigate(view, hashTarget);
    }
  };

  const renderHistoryBadge = () =>
    historyCount > 0 ? (
      <span className="nav-history-badge" aria-hidden="true">
        {historyCount}
      </span>
    ) : null;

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
        <a
          href="#top"
          className="brand-link"
          aria-label="PlantCare AI home"
          onClick={(e) => handleLinkClick(e, 'home', 'top')}
        >
          <span className="brand-mark" aria-hidden="true">
            <Leaf size={20} strokeWidth={2.2} />
          </span>
          <span className="brand-text">
            PlantCare <span className="brand-accent">AI</span>
          </span>
        </a>

        <nav className="nav-desktop" aria-label="Primary navigation">
          <a
            href="#scanner"
            className="nav-link"
            onClick={(e) => handleLinkClick(e, 'home', 'scanner')}
          >
            {t.scanner}
          </a>
          <a
            href="#crop-guide"
            className={`nav-link nav-guide-link ${activeView === 'crop-guide' ? 'is-active' : ''}`}
            aria-current={activeView === 'crop-guide' ? 'page' : undefined}
            onClick={(e) => handleLinkClick(e, 'crop-guide', 'crop-guide')}
          >
            <BookOpen size={15} aria-hidden="true" />
            <span>{t.cropGuide}</span>
          </a>
          <a
            href="#soil-scanner"
            className={`nav-link nav-guide-link ${activeView === 'soil-scanner' ? 'is-active' : ''}`}
            aria-current={activeView === 'soil-scanner' ? 'page' : undefined}
            onClick={(e) => handleLinkClick(e, 'soil-scanner', 'soil-scanner')}
          >
            <Droplets size={15} aria-hidden="true" />
            <span>{t.soilScanner}</span>
          </a>
          <a
            href="#history"
            className={`nav-link nav-history-link ${activeView === 'history' ? 'is-active' : ''}`}
            aria-current={activeView === 'history' ? 'page' : undefined}
            onClick={(e) => handleLinkClick(e, 'history', 'history')}
          >
            <History size={15} aria-hidden="true" />
            <span>{t.history}</span>
            {renderHistoryBadge()}
          </a>
          <a
            href="#voice-assistant"
            className="nav-link"
            onClick={(e) => handleLinkClick(e, 'home', 'voice-assistant')}
          >
            {t.voiceAssistant}
          </a>
          <a
            href="#how-it-works"
            className="nav-link"
            onClick={(e) => handleLinkClick(e, 'home', 'how-it-works')}
          >
            {t.howItWorks}
          </a>
          <a
            href="#learn"
            className="nav-link"
            onClick={(e) => handleLinkClick(e, 'home', 'learn')}
          >
            {t.learn}
          </a>
          {renderLanguageToggle()}
          <a
            href="#scanner"
            className="btn btn-primary nav-cta"
            onClick={(e) => handleLinkClick(e, 'home', 'scanner')}
          >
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
            <a
              href="#scanner"
              className="nav-mobile-link"
              onClick={(e) => handleLinkClick(e, 'home', 'scanner')}
            >
              {t.scanner}
            </a>
            <a
              href="#crop-guide"
              className={`nav-mobile-link nav-mobile-guide ${activeView === 'crop-guide' ? 'is-active' : ''}`}
              aria-current={activeView === 'crop-guide' ? 'page' : undefined}
              onClick={(e) => handleLinkClick(e, 'crop-guide', 'crop-guide')}
            >
              <BookOpen size={16} aria-hidden="true" />
              <span>{t.cropGuide}</span>
            </a>
            <a
              href="#soil-scanner"
              className={`nav-mobile-link nav-mobile-guide ${activeView === 'soil-scanner' ? 'is-active' : ''}`}
              aria-current={activeView === 'soil-scanner' ? 'page' : undefined}
              onClick={(e) => handleLinkClick(e, 'soil-scanner', 'soil-scanner')}
            >
              <Droplets size={16} aria-hidden="true" />
              <span>{t.soilScanner}</span>
            </a>
            <a
              href="#history"
              className={`nav-mobile-link nav-mobile-history ${activeView === 'history' ? 'is-active' : ''}`}
              aria-current={activeView === 'history' ? 'page' : undefined}
              onClick={(e) => handleLinkClick(e, 'history', 'history')}
            >
              <span className="nav-mobile-history-label">
                <History size={16} aria-hidden="true" />
                <span>{t.history}</span>
              </span>
              {renderHistoryBadge()}
            </a>
            <a
              href="#voice-assistant"
              className="nav-mobile-link"
              onClick={(e) => handleLinkClick(e, 'home', 'voice-assistant')}
            >
              {t.voiceAssistant}
            </a>
            <a
              href="#how-it-works"
              className="nav-mobile-link"
              onClick={(e) => handleLinkClick(e, 'home', 'how-it-works')}
            >
              {t.howItWorks}
            </a>
            <a
              href="#learn"
              className="nav-mobile-link"
              onClick={(e) => handleLinkClick(e, 'home', 'learn')}
            >
              {t.learn}
            </a>
            <a
              href="#scanner"
              className="btn btn-primary nav-mobile-cta"
              onClick={(e) => handleLinkClick(e, 'home', 'scanner')}
            >
              {t.cta}
            </a>
          </div>
        </nav>
      )}
    </header>
  );
}
