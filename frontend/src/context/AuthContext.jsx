
import {
  createContext,
  useContext,
  useEffect,
  useState,
} from 'react';

import api from '../api/client';
import {
  login as loginRequest,
  logout as logoutRequest,
} from '../api/auth';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    function handleSessionExpired() {
      setUser(null);
      window.dispatchEvent(new Event('auth:logout'));
    }

    window.addEventListener(
      'auth:session-expired',
      handleSessionExpired
    );

    return () => {
      window.removeEventListener(
        'auth:session-expired',
        handleSessionExpired
      );
    };
  }, []);

  async function signIn(credentials) {
    const loggedInUser = await loginRequest(credentials);
    setUser(loggedInUser);

    window.dispatchEvent(
    new CustomEvent('auth:login', {
      detail: {
        theme: loggedInUser.theme,
      },
    })
  );

    return loggedInUser;
  }

  async function signOut() {
    try {
      await logoutRequest();
    } finally {
      setUser(null);
      window.dispatchEvent(new Event('auth:logout'));
    }
  }

  const value = {
    user,
    loading,
    isAuthenticated: Boolean(user),
    signIn,
    signOut,
  };

  return (
    <AuthContext.Provider value={value}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const context = useContext(AuthContext);

  if (!context) {
    throw new Error(
      'useAuth must be used inside an AuthProvider.'
    );
  }

  return context;
}
