
export function validateRequired(value, fieldName) {
  if (!value || !value.trim()) {
    return `${fieldName} is required.`;
  }

  return '';
}

export function validateEmail(email) {
  if (!email || !email.trim()) {
    return 'Email is required.';
  }

  const emailPattern = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

  if (!emailPattern.test(email)) {
    return 'Please enter a valid email address.';
  }

  return '';
}

export function validatePassword(password) {
  if (!password) {
    return 'Password is required.';
  }

  if (password.length < 8) {
    return 'Password must be at least 8 characters.';
  }

  return '';
}

export function validatePasswordConfirmation(password, confirmation) {
  if (!confirmation) {
    return 'Please confirm your password.';
  }

  if (password !== confirmation) {
    return 'Passwords do not match.';
  }

  return '';
}
