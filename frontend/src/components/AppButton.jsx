
import { Button, CircularProgress } from '@mui/material';

export default function AppButton({
  loading = false,
  disabled = false,
  children,
  ...buttonProps
}) {
  return (
    <Button
      {...buttonProps}
      disabled={disabled || loading}
    >
      {loading && (
        <CircularProgress
          size={18}
          color="inherit"
          sx={{ mr: 1 }}
        />
      )}

      {children}
    </Button>
  );
}
