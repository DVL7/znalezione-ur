
import { AppBar, Toolbar,Typography,Button, 
    Box, Switch, FormControlLabel } from '@mui/material';

import { Link as RouterLink, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import AppButton from './AppButton';
import { useFormSettings } from '../context/FormSettingsContext';

export default function Navbar() {
  const { user, isAuthenticated, signOut, loading } = useAuth();
  const navigate = useNavigate();

  const { noValidate, toggleNoValidate } = useFormSettings();

  async function handleLogout() {
    try {
      await signOut();
      navigate('/login');
    } catch (error) {
      console.error('Logout failed:', error);
    }
  }

  return (
    <AppBar position="static">
      <Toolbar>
        <Typography
          variant="h6"
          component={RouterLink}
          to="/"
          sx={{
            color: 'inherit',
            textDecoration: 'none',
            flexGrow: 1,
          }}
        >
          SFWP
        </Typography>

        <Box sx={{ display: 'flex', gap: 1, alignItems: 'center' }}>
          <Button color="inherit" component={RouterLink} to="/">
            Home
          </Button>

        <FormControlLabel
            control={
                <Switch
                checked={noValidate}
                onChange={toggleNoValidate}
                />
            }
            label="Disable browser validation"
        />

          {!loading && !isAuthenticated && (
            <>
              <Button color="inherit" component={RouterLink} to="/login">
                Login
              </Button>

              <Button color="inherit" component={RouterLink} to="/register">
                Register
              </Button>
            </>
          )}

          {!loading && isAuthenticated && (
            <>
              <Button color="inherit" component={RouterLink} to="/me">
                My Account
              </Button>

              {user?.role === 'staff' && (
                <Button color="inherit" component={RouterLink} to="/staff">
                  Staff
                </Button>
              )}

              {user?.role === 'admin' && (
                <>
                  <Button color="inherit" component={RouterLink} to="/staff">
                    Staff
                  </Button>

                  <Button color="inherit" component={RouterLink} to="/admin">
                    Admin
                  </Button>
                </>
              )}

              <AppButton
                color="inherit"
                variant="outlined"
                onClick={handleLogout}
              >
                Logout
              </AppButton>
            </>
          )}
        </Box>
      </Toolbar>
    </AppBar>
  );
}
