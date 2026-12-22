
import { useState } from 'react';
import { Box, Container, TextField, Typography,
} from '@mui/material';
import { Link } from 'react-router-dom';

import AppButton from '../../components/AppButton';
import { useFormSettings } from '../../context/FormSettingsContext';
import { validateEmail } from '../../utils/validation';
import { forgotPassword } from '../../api/auth';

export default function ForgotPasswordPage() {
  const { noValidate } = useFormSettings();

  const [email, setEmail] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const [submitted, setSubmitted] = useState(false);

  async function handleSubmit(event) {
    event.preventDefault();

    const emailError = validateEmail(email);

    if (emailError) {
        setError(emailError);
        return;
    }

    setError('');
    setLoading(true);

    try {
        await forgotPassword(email);
        setSubmitted(true);
    } catch (error) {
        setError(error.userMessage ||
        'We could not process your request. Please try again later.'
        );
    } finally {
        setLoading(false);
    }
    }

  return (
    <Container maxWidth="sm">
      <Box sx={{ py: 6 }}>
        <Typography variant="h4" fontWeight="bold" gutterBottom>
          Forgot Password?
        </Typography>

        <Typography color="text.secondary" sx={{ mb: 3 }}>
          Enter your email address to request a password reset.
        </Typography>

        {submitted ? (
          <Typography color="success.main">
            If an account exists for this email, password reset
            instructions will be sent.
          </Typography>
        ) : (
          <Box
            component="form"
            noValidate={noValidate}
            onSubmit={handleSubmit}
            sx={{
              display: 'flex',
              flexDirection: 'column',
              gap: 2,
            }}
          >
            <TextField
              label="Email"
              type="email"
              value={email}
              onChange={(event) => {
                setEmail(event.target.value);
                setError('');
              }}
              error={Boolean(error)}
              helperText={error}
              required
              fullWidth
            />

            <AppButton
              type="submit"
              variant="contained"
              fullWidth
              loading={loading}
            >
              Send Reset Instructions
            </AppButton>
          </Box>
        )}

        <Typography sx={{ mt: 3 }}>
          Remembered your password?{' '}
          <Link to="/login">Back to Login</Link>
        </Typography>
      </Box>
    </Container>
  );
}
