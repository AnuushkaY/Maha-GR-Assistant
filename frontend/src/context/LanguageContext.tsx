import React, { createContext, useContext, useState } from 'react';

type Language = 'English' | 'Marathi';

interface LanguageContextType {
  language: Language;
  setLanguage: (lang: Language) => void;
  toggleLanguage: () => void;
  isMarathi: boolean;
}

const LanguageContext = createContext<LanguageContextType | undefined>(undefined);

export const LanguageProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [language, setLanguage] = useState<Language>('English');

  const toggleLanguage = () => {
    setLanguage((prev) => (prev === 'English' ? 'Marathi' : 'English'));
  };

  const isMarathi = language === 'Marathi';

  return (
    <LanguageContext.Provider value={{ language, setLanguage, toggleLanguage, isMarathi }}>
      {children}
    </LanguageContext.Provider>
  );
};

export const useLanguage = () => {
  const context = useContext(LanguageContext);
  if (!context) {
    throw new Error('useLanguage must be used within a LanguageProvider');
  }
  return context;
};
