import { useState } from 'react';
import {
  Box, Container, TextField, Typography,
} from '@mui/material';
import { Link, useSearchParams } from 'react-router-dom';

import AppButton from '../../components/AppButton';
import { useFormSettings } from '../../context/FormSettingsContext';
import { useNavigate } from 'react-router-dom';
import { resetPassword } from '../../api/auth';

import {
  validateEmail,
  validatePassword,
  validatePasswordConfirmation,
} from '../../utils/validation';

export default function ResetPasswordPage() {
  const { noValidate } = useFormSettings();
  const [searchParams] = useSearchParams();

  const token = searchParams.get('token') || '';
  const emailFromUrl = searchParams.get('email') || '';

  const navigate = useNavigate();

  const [email, setEmail] = useState(emailFromUrl);
  const [password, setPassword] = useState('');
  const [confirmation, setConfirmation] = useState('');

  const [errors, setErrors] = useState({});
  const [loading, setLoading] = useState(false);
  const [submitted, setSubmitted] = useState(false);

  function validateForm() {
    const newErrors = {
      email: validateEmail(email),
      password: validatePassword(password),
      confirmation: validatePasswordConfirmation(
        password,
        confirmation
      ),
    };

    setErrors(newErrors);

    return Object.values(newErrors).every(
      error => error === ''
    );
  }

    async function handleSubmit(event) {
     event.preventDefault();

     if (!token) {
       setErrors({
         general: 'The password reset link is invalid or missing.',
       });
       return;
     }

     const newErrors = {
       email: validateEmail(email),
       password: validatePassword(password),
       passwordConfirmation: validatePasswordConfirmation(
         password,
         passwordConfirmation
       ),
     };

     const hasErrors = Object.values(newErrors).some(Boolean);

     if (hasErrors) {
       setErrors(newErrors);
       return;
     }

     setErrors({});
     setLoading(true);

     try {
       await resetPassword({
         token,
         email,
         password,
         password_confirmation: passwordConfirmation,
       });

       setSubmitted(true);
     } catch (error) {
       const validationErrors = error.response?.data?.errors;

       if (validationErrors) {
         setErrors({
           general: error.response?.data?.message ||
             'Please check the information you entered.',
           email: validationErrors.email?.[0] || '',
           password: validationErrors.password?.[0] || '',
         });
       } else {
         setErrors({
           general:
             error.response?.data?.message ||
             error.userMessage ||
             'Password reset failed. Please try again.',
         });
       }
     } finally {
       setLoading(false);
     }
    }   

  return (
    <Container maxWidth="sm">
      <Box sx={{ py: 6 }}>
        <Typography variant="h4" fontWeight="bold" gutterBottom>
          Reset Password
        </Typography>

        {submitted ? (
          <>
            <Typography color="success.main">
              Your password reset request passed frontend validation.
            </Typography>

            <Link to="/login">Go to Login</Link>
          </>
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
            {errors.token && (
              <Typography color="error">
                {errors.token}
              </Typography>
            )}

            <TextField
              label="Email"
              type="email"
              value={email}
              onChange={event => setEmail(event.target.value)}
              error={Boolean(errors.email)}
              helperText={errors.email}
              required
              fullWidth
            />

            <TextField
              label="New Password"
              type="password"
              value={password}
              onChange={event => setPassword(event.target.value)}
              error={Boolean(errors.password)}
              helperText={errors.password}
              required
              fullWidth
            />

            <TextField
              label="Confirm New Password"
              type="password"
              value={confirmation}
              onChange={event => setConfirmation(event.target.value)}
              error={Boolean(errors.confirmation)}
              helperText={errors.confirmation}
              required
              fullWidth
            />

            <AppButton
              type="submit"
              variant="contained"
              fullWidth
              loading={loading}
            >
              Reset Password
            </AppButton>
          </Box>
        )}
      </Box>
    </Container>
  );
}
