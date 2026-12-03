import { createContext, useContext, useEffect, useState } from 'react';

const STORAGE_KEY = 'plantcare_language';
export const SUPPORTED_LANGUAGES = ['en', 'kn'];

export function getInitialLanguage(storage = typeof window !== 'undefined' ? window.localStorage : null) {
  try {
    const saved = storage?.getItem(STORAGE_KEY);
    if (saved === 'en' || saved === 'kn') return saved;
  } catch {
    // Ignore storage access errors
  }
  return 'en';
}

const LanguageContext = createContext({
  language: 'en',
  setLanguage: () => {},
});

export function LanguageProvider({ children }) {
  const [language, setLanguageState] = useState(() => getInitialLanguage());

  useEffect(() => {
    try {
      window.localStorage.setItem(STORAGE_KEY, language);
    } catch {
      // Ignore storage write errors
    }
    if (typeof document !== 'undefined') {
      document.documentElement.lang = language === 'kn' ? 'kn' : 'en';
    }
  }, [language]);

  const setLanguage = (nextLang) => {
    if (nextLang === 'en' || nextLang === 'kn') {
      setLanguageState(nextLang);
    }
  };

  return (
    <LanguageContext.Provider value={{ language, setLanguage }}>
      {children}
    </LanguageContext.Provider>
  );
}

export function useLanguage() {
  return useContext(LanguageContext);
}
