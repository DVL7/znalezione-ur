import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import './index.css';
import App from './App.jsx';
import { AppThemeProvider } from './theme/ThemeContext.jsx';
import { FormSettingsProvider } from './context/FormSettingsContext.jsx';
import { AuthProvider } from './context/AuthContext';

createRoot(document.getElementById('root')).render(
  <StrictMode>
    <AuthProvider>
      <AppThemeProvider>
        <FormSettingsProvider>
          <App />
        </FormSettingsProvider>
      </AppThemeProvider>
    </AuthProvider>
  </StrictMode>
);
