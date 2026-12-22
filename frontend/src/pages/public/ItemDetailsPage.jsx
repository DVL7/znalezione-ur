import { useEffect, useState } from 'react';
import { useParams, Link as RouterLink } from 'react-router-dom';
import {Container, Typography, Box, Paper, Button, Alert,} from '@mui/material';

import { getFoundItem } from '../../api/items';
import Loader from '../../components/Loader';

export default function ItemDetailsPage() {
  const { id } = useParams();

  const [item, setItem] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    async function loadItem() {
      try {
        setLoading(true);
        setError('');

        const result = await getFoundItem(id);

        // Supports either { item: {...} } or a direct item response.
        setItem(result.item ?? result);
      } catch (err) {
        setError(
          err.response?.data?.message ||
          err.userMessage ||
          'Unable to load this item.'
        );
      } finally {
        setLoading(false);
      }
    }

    loadItem();
  }, [id]);

  if (loading) {
    return <Loader message="Loading item details..." />;
  }

  if (error) {
    return (
      <Container sx={{ mt: 4 }}>
        <Alert severity="error">{error}</Alert>
        <Button component={RouterLink} to="/" sx={{ mt: 2 }}>
          Back to found items
        </Button>
      </Container>
    );
  }

  if (!item) {
    return (
      <Container sx={{ mt: 4 }}>
        <Alert severity="info">Item not found.</Alert>
        <Button component={RouterLink} to="/" sx={{ mt: 2 }}>
          Back to found items
        </Button>
      </Container>
    );
  }

  return (
    <Container maxWidth="md" sx={{ mt: 4, mb: 4 }}>
      <Button component={RouterLink} to="/" sx={{ mb: 2 }}>
        Back to found items
      </Button>

      <Paper sx={{ p: 3 }}>
        <Typography variant="h4" component="h1" gutterBottom>
          {item.title}
        </Typography>

        <Typography color="text.secondary" sx={{ mb: 3 }}>
          Found item details
        </Typography>

        <Box sx={{ mb: 2 }}>
          <Typography variant="subtitle2">Description</Typography>
          <Typography sx={{ whiteSpace: 'pre-wrap' }}>
            {item.description?.trim() || 'No description provided.'}
          </Typography>
        </Box>

        <Box sx={{ mb: 2 }}>
          <Typography variant="subtitle2">Category</Typography>
          <Typography>
            {item.category?.name || item.category || 'Not specified'}
          </Typography>
        </Box>

        <Box sx={{ mb: 2 }}>
          <Typography variant="subtitle2">Date found</Typography>
          <Typography>
            {item.found_at
              ? new Date(item.found_at).toLocaleDateString()
              : 'Not specified'}
          </Typography>
        </Box>

        <Box sx={{ mb: 2 }}>
          <Typography variant="subtitle2">Collection point</Typography>
          <Typography>
            {item.collection_point?.name ||
              item.collection_point ||
              'Not specified'}
          </Typography>
        </Box>
      </Paper>
    </Container>
  );
}
