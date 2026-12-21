// frontend/src/pages/NotFoundPage.tsx
import React from 'react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';

export const NotFoundPage: React.FC = () => {
  const { t } = useTranslation();

  return (
    <div className="max-w-md mx-auto rounded-xl border border-slate-800 bg-slate-900 p-8 text-center space-y-4">
      <div className="text-4xl font-mono font-bold text-cyan-400" dir="ltr">
        {t('notFound.code')}
      </div>
      <h1 className="text-lg font-semibold text-white">{t('notFound.title')}</h1>
      <p className="text-sm text-slate-400">{t('notFound.body')}</p>
      <Link
        to="/"
        className="inline-block px-4 py-2 rounded-lg bg-cyan-600 hover:bg-cyan-500 text-white text-sm font-medium"
      >
        {t('notFound.return')}
      </Link>
    </div>
  );
};