import React from 'react';
import { NavLink, Outlet } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { Activity, Droplet, Droplets, FlaskConical, Languages, MessageSquareWarning, Settings } from 'lucide-react';
import { switchLanguage } from '../i18n';

export const AppShell: React.FC = () => {
  const { t, i18n } = useTranslation();
  const activeLang = i18n.language === 'en' ? 'en' : 'ar';

  return (
    <div
      className="min-h-screen flex flex-col bg-gradient-to-b from-sky-50 via-white to-blue-50/60 text-slate-800 relative overflow-x-hidden"
      style={{
        backgroundImage:
          'radial-gradient(circle at 12% 8%, rgba(14, 165, 233, 0.08) 0%, transparent 28%), radial-gradient(circle at 88% 18%, rgba(37, 99, 235, 0.07) 0%, transparent 32%), radial-gradient(circle at 50% 92%, rgba(6, 182, 212, 0.08) 0%, transparent 35%)',
      }}
    >
      <header className="sticky top-0 z-20 border-b border-sky-200/80 bg-white/90 backdrop-blur-md shadow-sm">
        <div className="h-1 w-full bg-gradient-to-r from-sky-400 via-blue-600 to-cyan-400" />
        <div className="max-w-7xl mx-auto px-6 py-3.5 flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-3.5">
            <div className="relative h-11 w-11 rounded-full rounded-tr-none -rotate-45 bg-gradient-to-br from-sky-400 to-blue-600 shadow-md shadow-sky-500/25 flex items-center justify-center text-white">
              <Droplets className="w-5 h-5 rotate-45" />
            </div>
            <div>
              <div className="flex items-center gap-2.5">
                <span className="text-lg font-bold tracking-tight text-slate-900">
                  {t('app.title')}
                </span>
                <span className="inline-flex items-center gap-1 text-xs font-medium px-2.5 py-0.5 rounded-full bg-sky-100 text-blue-700 border border-sky-200">
                  <Droplet className="w-3 h-3 fill-sky-500 text-sky-600" />
                  {t('app.stage')}
                </span>
              </div>
              <p className="text-xs text-slate-500 mt-0.5">{t('app.subtitle')}</p>
            </div>
          </div>

          <div className="flex items-center gap-2.5">
            <nav className="flex items-center gap-1.5 bg-sky-50/90 p-1 rounded-full border border-sky-200/80">
              <NavLink
                to="/"
                end
                className={({ isActive }) =>
                  `flex items-center gap-2 px-4 py-1.5 rounded-full text-sm font-medium transition-all ${
                    isActive
                      ? 'bg-gradient-to-r from-sky-500 to-blue-600 text-white shadow-sm shadow-blue-500/25'
                      : 'text-slate-600 hover:text-blue-700 hover:bg-white/80'
                  }`
                }
              >
                <Activity className="w-4 h-4" />
                <span>{t('nav.dashboard')}</span>
              </NavLink>

              <NavLink
                to="/simulation"
                className={({ isActive }) =>
                  `flex items-center gap-2 px-4 py-1.5 rounded-full text-sm font-medium transition-all ${
                    isActive
                      ? 'bg-gradient-to-r from-sky-500 to-blue-600 text-white shadow-sm shadow-blue-500/25'
                      : 'text-slate-600 hover:text-blue-700 hover:bg-white/80'
                  }`
                }
              >
                <FlaskConical className="w-4 h-4" />
                <span>{t('nav.simulation')}</span>
              </NavLink>
            <NavLink to="/digital-twin" className={({ isActive }) => `px-3 py-1.5 rounded-full text-xs font-semibold transition-all ${isActive ? 'bg-slate-900 text-sky-300 shadow-xs' : 'text-slate-600 hover:bg-sky-50'}`}>3D Twin & Radar</NavLink>

              <NavLink
                to="/forecasting"
                className={({ isActive }) =>
                  `flex items-center gap-2 px-4 py-1.5 rounded-full text-sm font-medium transition-all ${
                    isActive
                      ? 'bg-gradient-to-r from-sky-500 to-blue-600 text-white shadow-sm shadow-blue-500/25'
                      : 'text-slate-600 hover:text-blue-700 hover:bg-white/80'
                  }`
                }
              >
                <Droplets className="w-4 h-4" />
                <span>{t('nav.forecasting')}</span>
              </NavLink>

              <NavLink
                to="/community"
                className={({ isActive }) =>
                  `flex items-center gap-2 px-4 py-1.5 rounded-full text-sm font-medium transition-all ${
                    isActive
                      ? 'bg-gradient-to-r from-sky-500 to-blue-600 text-white shadow-sm shadow-blue-500/25'
                      : 'text-slate-600 hover:text-blue-700 hover:bg-white/80'
                  }`
                }
              >
                <MessageSquareWarning className="w-4 h-4" />
                <span>{t('nav.community')}</span>
              </NavLink>

              <NavLink
                to="/settings"
                className={({ isActive }) =>
                  `flex items-center gap-2 px-4 py-1.5 rounded-full text-sm font-medium transition-all ${
                    isActive
                      ? 'bg-gradient-to-r from-sky-500 to-blue-600 text-white shadow-sm shadow-blue-500/25'
                      : 'text-slate-600 hover:text-blue-700 hover:bg-white/80'
                  }`
                }
              >
                <Settings className="w-4 h-4" />
                <span>{t('nav.settings')}</span>
              </NavLink>
            </nav>

            <button
              type="button"
              data-testid="language-switcher"
              onClick={() => switchLanguage(activeLang === 'ar' ? 'en' : 'ar')}
              className="flex items-center gap-1.5 px-3.5 py-2 rounded-full border border-sky-200 bg-white hover:bg-sky-50 text-sm font-medium text-blue-700 shadow-xs transition-colors"
            >
              <Languages className="w-4 h-4 text-sky-500" />
              <span>{activeLang === 'ar' ? 'English' : 'العربية'}</span>
            </button>
          </div>
        </div>
      </header>

      <main className="flex-1 max-w-7xl w-full mx-auto px-6 py-7 relative z-10">
        <Outlet />
      </main>
    </div>
  );
};


