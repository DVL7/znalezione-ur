
import { useEffect, useState } from 'react';
import { Box, Typography } from '@mui/material';

export default function AppImage({
  src,
  alt = 'Item image',
}) {
  const [hasError, setHasError] = useState(false);

  useEffect(() => {
    setHasError(false);
  }, [src]);

  if (!src || hasError) {
    return (
      <Box
        sx={{
          p: 3,
          bgcolor: 'action.hover',
          borderRadius: 2,
          textAlign: 'center',
        }}
      >
        <Typography color="text.secondary">
          Image unavailable
        </Typography>
      </Box>
    );
  }

  return (
    <Box
      component="img"
      src={src}
      alt={alt}
      onError={() => setHasError(true)}
      sx={{
        display: 'block',
        maxWidth: '100%',
        width: '100%',
        height: 'auto',
        objectFit: 'contain',
        borderRadius: 2,
      }}
    />
  );
}
