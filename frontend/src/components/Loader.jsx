
import { Box, CircularProgress, Typography } from '@mui/material';

export default function Loader({ message = 'Loading...' }) {
  return (
    <Box
      sx={{
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        justifyContent: 'center',
        gap: 2,
        py: 4,
      }}
    >
      <CircularProgress />
      <Typography color="text.secondary">
        {message}
      </Typography>
    </Box>
  );
}
