import { DigitalTwinView } from './components/DigitalTwinView';
// frontend/src/App.tsx
import React from 'react';
import { BrowserRouter, Route, Routes } from 'react-router-dom';
import { AppShell } from './components/AppShell';
import { DashboardPage } from './pages/DashboardPage';
import { ProcessSimulationView } from './components/ProcessSimulationView';
import { ForecastingUncertaintyView } from './components/ForecastingUncertaintyView';
import { CommunityIncidentView } from './components/CommunityIncidentView';
import { SettingsPage } from './pages/SettingsPage';
import { NotFoundPage } from './pages/NotFoundPage';

export const App: React.FC = () => {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<AppShell />}>
          <Route index element={<DashboardPage />} />
          <Route path="simulation" element={<ProcessSimulationView />} />
          <Route path="digital-twin" element={<DigitalTwinView />} />
          <Route path="forecasting" element={<ForecastingUncertaintyView />} />
          <Route path="community" element={<CommunityIncidentView />} />
          <Route path="settings" element={<SettingsPage />} />
          <Route path="*" element={<NotFoundPage />} />
        </Route>
      </Routes>
    </BrowserRouter>
  );
};

export default App;



