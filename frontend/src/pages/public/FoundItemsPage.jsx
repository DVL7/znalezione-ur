import { useEffect, useState } from 'react';

import { Container, Typography, TextField,
  MenuItem, Box, Alert, Button,} from '@mui/material';

import { Link as RouterLink } from 'react-router-dom';  

import { getFoundItems } from '../../api/items';
import Loader from '../../components/Loader';
import AppTable from '../../components/AppTable';



export default function FoundItemsPage() {
  const [items, setItems] = useState([]);
  const [categories, setCategories] = useState([]);

  const [category, setCategory] = useState('');
  const [dateFrom, setDateFrom] = useState('');
  const [dateTo, setDateTo] = useState('');

  const [page, setPage] = useState(1);
  const [rowsPerPage, setRowsPerPage] = useState(10);
  const [total, setTotal] = useState(0);

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  async function loadItems(
    requestedPage = page,
    requestedRowsPerPage = rowsPerPage
    ) {
    setLoading(true);
    setError('');

    try {
        const result = await getFoundItems({
        page: requestedPage,
        per_page: requestedRowsPerPage,
        category: category || undefined,
        date_from: dateFrom || undefined,
        date_to: dateTo || undefined,
        });

        setItems(result.data || []);
        setCategories(result.categories || []);
        setTotal(result.meta?.total ?? result.total ?? 0);

        setPage(requestedPage);
        setRowsPerPage(requestedRowsPerPage);
    } catch (err) {
        setError(
        err.userMessage ||
        err.response?.data?.message ||
        'Could not load found items.'
        );
    } finally {
        setLoading(false);
    }
  }

  useEffect(() => {
    loadItems();
  }, []);

  const columns = [
  {
    id: 'title',
    label: 'Item',
    render: (row) => (
      <Button
        component={RouterLink}
        to={`/items/${row.id}`}
        variant="text"
      >
        {row.title}
      </Button>
    ),
  },
  {
    id: 'category',
    label: 'Category',
  },
  {
    id: 'found_at',
    label: 'Date found',
  },
  {
    id: 'collection_point',
    label: 'Collection point',
  },
];

  return (
    <Container sx={{ py: 4 }}>
      <Typography variant="h4" gutterBottom>
        Found Items
      </Typography>

      <Typography color="text.secondary" sx={{ mb: 3 }}>
        Browse items that have been found and reported.
      </Typography>

      {/* Filters */}
      <Box
        sx={{
          display: 'flex',
          gap: 2,
          flexWrap: 'wrap',
          mb: 3,
        }}
      >
        <TextField
          select
          label="Category"
          value={category}
          onChange={(event) => setCategory(event.target.value)}
          sx={{ minWidth: 200 }}
        >
          <MenuItem value="">All categories</MenuItem>

          {categories.map((item) => (
            <MenuItem key={item.id} value={item.id}>
              {item.name}
            </MenuItem>
          ))}
        </TextField>

        <TextField
          type="date"
          label="Found from"
          value={dateFrom}
          onChange={(event) => setDateFrom(event.target.value)}
          slotProps={{ inputLabel: { shrink: true } }}
        />

        <TextField
          type="date"
          label="Found to"
          value={dateTo}
          onChange={(event) => setDateTo(event.target.value)}
          slotProps={{ inputLabel: { shrink: true } }}
        />

        <Button variant="contained" onClick={() => loadItems(1)}
            disabled={loading}>
            Apply filters
        </Button>
      </Box>

      {error && (
        <Alert severity="error" sx={{ mb: 2 }}>
          {error}
        </Alert>
      )}

      {loading ? (
        <Loader message="Loading found items..." />
      ) : (
        <AppTable
    columns={columns}
    rows={items}
    getRowId={(row) => row.id}
    emptyMessage="No found items match your filters."
    page={page}
    rowsPerPage={rowsPerPage}
    total={total}
    onPageChange={(newPage) => loadItems(newPage)}
    onRowsPerPageChange={(newSize) => loadItems(1, newSize)}
    />
      )}
    </Container>
  );
}
