
import { useState } from 'react';
import {Box, Container, TextField, Typography,
} from '@mui/material';
import { Link } from 'react-router-dom';

import AppButton from '../../components/AppButton';
import { useFormSettings } from '../../context/FormSettingsContext';

import {validateRequired, validateEmail, 
validatePassword, validatePasswordConfirmation,
} from '../../utils/validation';

import { useNavigate } from 'react-router-dom';
import { register } from '../../api/auth';

export default function RegisterPage() {
  const { noValidate } = useFormSettings();

  const navigate = useNavigate();
const [successMessage, setSuccessMessage] = useState('');

  const [formData, setFormData] = useState({
    name: '',
    email: '',
    password: '',
    passwordConfirmation: '',
  });

  const [errors, setErrors] = useState({});
  const [loading, setLoading] = useState(false);

  function handleChange(event) {
    const { name, value } = event.target;

    setFormData(previous => ({
      ...previous,
      [name]: value,
    }));

    // Clear the error for the field being edited.
    setErrors(previous => ({
      ...previous,
      [name]: '',
    }));
  }

  function validateForm() {
    const newErrors = {
      name: validateRequired(formData.name, 'Name'),
      email: validateEmail(formData.email),
      password: validatePassword(formData.password),
      passwordConfirmation: validatePasswordConfirmation(
        formData.password,
        formData.passwordConfirmation
      ),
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
    setErrors({});
    setSuccessMessage('');

    try {
        await register({
        name: formData.name,
        email: formData.email,
        password: formData.password,
        password_confirmation: formData.passwordConfirmation,
        });

        setSuccessMessage(
        'Your account has been created successfully. You can now log in.'
        );

        setTimeout(() => {
        navigate('/login');
        }, 2000);

    } catch (error) {
        const responseErrors = error.response?.data?.errors;

        if (responseErrors) {
        // Convert Laravel validation errors into frontend errors.
        setErrors({
            name: responseErrors.name?.[0] || '',
            email: responseErrors.email?.[0] || '',
            password: responseErrors.password?.[0] || '',
            passwordConfirmation:
            responseErrors.password_confirmation?.[0] || '',
        });
        } else {
        setErrors({
            general:
            error.response?.data?.message ||
            error.userMessage ||
            'Registration failed. Please try again.',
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
          Create an Account
        </Typography>

        <Typography color="text.secondary" sx={{ mb: 3 }}>
          Register to use the Lost and Found System.
        </Typography>

        {successMessage && (
            <Typography color="success.main" sx={{ mb: 2 }}>
                {successMessage}
            </Typography>
        )}

        {errors.general && (
            <Typography color="error" sx={{ mb: 2 }}>
                {errors.general}
            </Typography>
        )}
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
            label="Full Name"
            name="name"
            value={formData.name}
            onChange={handleChange}
            error={Boolean(errors.name)}
            helperText={errors.name}
            required
            fullWidth
          />

          <TextField
            label="Email"
            name="email"
            type="email"
            value={formData.email}
            onChange={handleChange}
            error={Boolean(errors.email)}
            helperText={errors.email}
            required
            fullWidth
          />

          <TextField
            label="Password"
            name="password"
            type="password"
            value={formData.password}
            onChange={handleChange}
            error={Boolean(errors.password)}
            helperText={errors.password}
            required
            fullWidth
          />

          <TextField
            label="Confirm Password"
            name="passwordConfirmation"
            type="password"
            value={formData.passwordConfirmation}
            onChange={handleChange}
            error={Boolean(errors.passwordConfirmation)}
            helperText={errors.passwordConfirmation}
            required
            fullWidth
          />

          <AppButton
            type="submit"
            variant="contained"
            fullWidth
            loading={loading}
          >
            Register
          </AppButton>

          <Typography textAlign="center">
            Already have an account?{' '}
            <Link to="/login">Login</Link>
          </Typography>
        </Box>
      </Box>
    </Container>
  );
}
