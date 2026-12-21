import React from 'react';
import { useTranslation } from 'react-i18next';
import { Droplets, Globe, Server } from 'lucide-react';
import { switchLanguage } from '../i18n';

export const SettingsPage: React.FC = () => {
  const { t, i18n } = useTranslation();
  const activeLang = i18n.language === 'en' ? 'en' : 'ar';

  return (
    <div className="max-w-3xl space-y-6">
      <div className="flex items-center gap-3">
        <div className="h-10 w-10 rounded-full rounded-tr-none -rotate-45 bg-gradient-to-br from-sky-400 to-blue-600 flex items-center justify-center text-white shadow-sm">
          <Droplets className="w-5 h-5 rotate-45" />
        </div>
        <h1 className="text-lg font-bold text-slate-900">{t('settings.heading')}</h1>
      </div>

      <div className="rounded-3xl border border-sky-200 bg-white p-6 shadow-xs space-y-4">
        <div className="flex items-center gap-2 text-blue-700 font-bold text-sm">
          <Globe className="w-4 h-4" />
          <span>{t('settings.langTitle')}</span>
        </div>
        <p className="text-xs text-slate-600">{t('settings.langDesc')}</p>
        <div className="flex flex-wrap gap-3">
          <button
            type="button"
            onClick={() => switchLanguage('ar')}
            className={`px-4 py-2 rounded-full text-sm font-semibold border transition-all ${
              activeLang === 'ar'
                ? 'bg-blue-600 border-blue-600 text-white shadow-xs'
                : 'bg-sky-50 border-sky-200 text-slate-700 hover:bg-sky-100'
            }`}
          >
            {t('settings.arabic')}
          </button>
          <button
            type="button"
            onClick={() => switchLanguage('en')}
            className={`px-4 py-2 rounded-full text-sm font-semibold border transition-all ${
              activeLang === 'en'
                ? 'bg-blue-600 border-blue-600 text-white shadow-xs'
                : 'bg-sky-50 border-sky-200 text-slate-700 hover:bg-sky-100'
            }`}
          >
            {t('settings.english')}
          </button>
        </div>
      </div>

      <div className="rounded-3xl border border-sky-200 bg-white p-6 shadow-xs space-y-3">
        <div className="flex items-center gap-2 text-blue-700 font-bold text-sm">
          <Server className="w-4 h-4" />
          <span>{t('settings.runtimeTitle')}</span>
        </div>
        <div className="text-xs text-slate-600">
          {t('settings.hostLabel')}: <span className="font-mono font-semibold text-slate-900">http://127.0.0.1:8000</span>
        </div>
        <p className="text-xs text-slate-500 pt-2 border-t border-sky-100">{t('settings.safetyNote')}</p>
      </div>
    </div>
  );
};
