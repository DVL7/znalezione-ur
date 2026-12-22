
import { useState } from 'react';
import {Box, Container, TextField, Typography,
  FormControlLabel, Switch,
} from '@mui/material';
import { useNavigate } from 'react-router-dom';
import { login } from '../../api/auth';

import { validateEmail, validatePassword } from '../../utils/validation';
import { useFormSettings } from '../../context/FormSettingsContext';
import { Link } from 'react-router-dom';
import AppButton from '../../components/AppButton';
import { useAuth } from '../../context/AuthContext';

export default function LoginPage() {
  const { noValidate, setNoValidate } = useFormSettings();

  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');

  const [errors, setErrors] = useState({});
  const [loading, setLoading] = useState(false);

  const navigate = useNavigate();
  const { signIn } = useAuth();

  function validateForm() {
    const newErrors = {
      email: validateEmail(email),
      password: validatePassword(password),
    };

    setErrors(newErrors);

    return Object.values(newErrors).every(
      error => error === ''
    );
  }

  
  async function handleSubmit(event) {
    event.preventDefault();

    if (!validateForm()) {
      return;
    }

    setLoading(true);

    try {
      await signIn({ email, password });
      navigate('/');
      
    } catch (error) {
      const message =
        error.response?.data?.message ||
        error.userMessage ||
        'Login failed. Please check your credentials.';

      setErrors(previous => ({
        ...previous,
        general: message,
      }));
    } finally {
      setLoading(false);
    }
  }


  return (
    <Container maxWidth="sm">
      <Box sx={{ py: 6 }}>
        <Typography variant="h4" fontWeight="bold" gutterBottom>
          Login
        </Typography>

        <Typography color="text.secondary" sx={{ mb: 3 }}>
          Enter your account details to continue.
        </Typography>

        <FormControlLabel
          control={
            <Switch
              checked={noValidate}
              onChange={(event) =>
                setNoValidate(event.target.checked)
              }
            />
          }
          label="Disable browser validation (noValidate)"
        />

        <Box
          component="form"
          noValidate={noValidate}
          onSubmit={handleSubmit}
          sx={{
            display: 'flex',
            flexDirection: 'column',
            gap: 2,
            mt: 2,
          }}
        >
          <TextField
            label="Email"
            type="email"
            fullWidth
            required
            value={email}
            onChange={(event) => {
              setEmail(event.target.value);
              setErrors(previous => ({
                ...previous,
                email: '',
              }));
            }}
            error={Boolean(errors.email)}
            helperText={errors.email}
          />

          <TextField
            label="Password"
            type="password"
            fullWidth
            required
            value={password}
            onChange={(event) => {
              setPassword(event.target.value);
              setErrors(previous => ({
                ...previous,
                password: '',
              }));
            }}
            error={Boolean(errors.password)}
            helperText={errors.password}
          />

          <Typography textAlign="right">
            <Link to="/forgot-password">Forgot Password?</Link>
          </Typography>

          <AppButton
            type="submit"
            variant="contained"
            fullWidth
            loading={loading}
          >
            Login
          </AppButton>
        </Box>
      </Box>
    </Container>
  );
}
