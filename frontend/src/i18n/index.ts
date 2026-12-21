// frontend/src/i18n/index.ts
import i18n from 'i18next';
import { initReactI18next } from 'react-i18next';
import ar from './locales/ar.json';
import en from './locales/en.json';

const STORAGE_KEY = 'aquaplan_locale';

export function getSavedLanguage(): 'ar' | 'en' {
  return window.localStorage.getItem(STORAGE_KEY) === 'en' ? 'en' : 'ar';
}

export function applyDirection(lang: 'ar' | 'en'): void {
  document.documentElement.lang = lang;
  document.documentElement.dir = lang === 'ar' ? 'rtl' : 'ltr';
  window.localStorage.setItem(STORAGE_KEY, lang);
}

const initial = getSavedLanguage();
applyDirection(initial);

void i18n.use(initReactI18next).init({
  resources: {
    ar: { translation: ar },
    en: { translation: en },
  },
  lng: initial,
  fallbackLng: 'en',
  interpolation: { escapeValue: false },
});

export function switchLanguage(lang: 'ar' | 'en'): void {
  applyDirection(lang);
  void i18n.changeLanguage(lang);
}

export default i18n;