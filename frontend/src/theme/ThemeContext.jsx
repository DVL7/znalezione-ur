
import {
  createContext,
  useContext,
  useMemo,
  useState,
  useEffect,
} from 'react';

import {
  createTheme,
  ThemeProvider as MuiThemeProvider,
} from '@mui/material/styles';

import CssBaseline from '@mui/material/CssBaseline';
import { updateMyTheme } from '../api/auth';

const ThemeContext = createContext(null);

export function AppThemeProvider({ children }) {
  const [mode, setMode] = useState('light');
  const [isAuthenticated, setIsAuthenticated] = useState(false);
  const [saving, setSaving] = useState(false);
  const [saveError, setSaveError] = useState('');

  useEffect(() => {
    function handleLogin(event) {
      const savedTheme = event.detail?.theme;

      setMode(
        savedTheme === 'dark' ? 'dark' : 'light'
      );

      setIsAuthenticated(true);
    }

    function handleLogout() {
      setIsAuthenticated(false);
      setMode('light');
      setSaveError('');
    }

    window.addEventListener('auth:login', handleLogin);
    window.addEventListener('auth:logout', handleLogout);

    return () => {
      window.removeEventListener('auth:login', handleLogin);
      window.removeEventListener('auth:logout', handleLogout);
    };
  }, []);

  const theme = useMemo(
    () =>
      createTheme({
        palette: {
          mode,
          primary: {
            main: '#6750A4',
          },
          secondary: {
            main: '#625B71',
          },
        },
      }),
    [mode]
  );

  async function toggleTheme() {
    if (saving) return;

    const previousMode = mode;
    const newMode = mode === 'light' ? 'dark' : 'light';

    // Update the screen immediately.
    setMode(newMode);
    setSaveError('');

    // Visitors who are not logged in only change the local theme.
    if (!isAuthenticated) return;

    setSaving(true);

    try {
      await updateMyTheme(newMode);
    } catch (error) {
      // Restore the previous theme if saving fails.
      setMode(previousMode);

      setSaveError(
        error.response?.data?.message ||
        'Could not save your theme preference.'
      );
    } finally {
      setSaving(false);
    }
  }

  const contextValue = {
    mode,
    toggleTheme,
    setMode,
    saving,
    saveError,
  };

  return (
    <ThemeContext.Provider value={contextValue}>
      <MuiThemeProvider theme={theme}>
        <CssBaseline />
        {children}
      </MuiThemeProvider>
    </ThemeContext.Provider>
  );
}

export function useThemeMode() {
  const context = useContext(ThemeContext);

  if (!context) {
    throw new Error(
      'useThemeMode must be used inside AppThemeProvider'
    );
  }

  return context;
}
