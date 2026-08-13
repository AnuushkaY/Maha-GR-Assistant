import React from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { LanguageProvider } from './context/LanguageContext';
import { Layout } from './components/layout/Layout';
import { Dashboard } from './pages/Dashboard';
import { GovernmentGRs } from './pages/GovernmentGRs';
import { AIAssistant } from './pages/AIAssistant';
import { DraftGR } from './pages/DraftGR';
import { UploadGR } from './pages/UploadGR';
import { Services } from './pages/Services';

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      refetchOnWindowFocus: false,
      retry: 1,
    },
  },
});

export const App: React.FC = () => {
  return (
    <QueryClientProvider client={queryClient}>
      <LanguageProvider>
        <BrowserRouter>
          <Routes>
            <Route path="/" element={<Layout />}>
              <Route index element={<Dashboard />} />
              <Route path="government-grs" element={<GovernmentGRs />} />
              <Route path="ai-assistant" element={<AIAssistant />} />
              <Route path="draft-gr" element={<DraftGR />} />
              <Route path="upload-gr" element={<UploadGR />} />
              <Route path="services" element={<Services />} />
              <Route path="*" element={<Navigate to="/" replace />} />
            </Route>
          </Routes>
        </BrowserRouter>
      </LanguageProvider>
    </QueryClientProvider>
  );
};

export default App;
