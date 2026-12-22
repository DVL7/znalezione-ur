import { useEffect, useState } from "react";
import { Container, Typography, Button, Alert, Box } from "@mui/material";

import { Link as RouterLink } from "react-router-dom";
import { useNavigate } from "react-router-dom";
import Loader from "../../components/Loader";
import AppTable from "../../components/AppTable";
import { getMyLostItems, deleteLostItem } from "../../api/items";

export default function MyLostItemsPage() {
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const navigate = useNavigate();

  useEffect(() => {
    async function loadItems() {
      try {
        setLoading(true);
        setError("");

        const result = await getMyLostItems();

        setItems(result.data || []);
      } catch (err) {
        setError(
          err.userMessage ||
            err.response?.data?.message ||
            "Could not load your lost-item reports.",
        );
      } finally {
        setLoading(false);
      }
    }

    loadItems();
  }, []);

  async function handleDelete(id) {
    const confirmed = window.confirm(
      "Are you sure you want to delete this lost-item report?",
    );

    if (!confirmed) return;

    try {
      await deleteLostItem(id);

      setItems((previous) => previous.filter((item) => item.id !== id));
    } catch (error) {
      setError(
        error.response?.data?.message || "Could not delete this report.",
      );
    }
  }

  const columns = [
    {
      id: "title",
      label: "Item",
    },
    {
      id: "category",
      label: "Category",
    },
    {
      id: "lost_at",
      label: "Date lost",
    },
    {
      id: "status",
      label: "Status",
    },
    {
      id: "actions",
      label: "Actions",
      render: (row) => (
        <Box sx={{ display: "flex", gap: 1 }}>
          <Button
            size="small"
            variant="outlined"
            onClick={() => navigate(`/me/lost-items/${row.id}/edit`)}
          >
            Edit
          </Button>

          <Button
            size="small"
            color="error"
            variant="outlined"
            onClick={() => handleDelete(row.id)}
          >
            Delete
          </Button>
        </Box>
      ),
    },
  ];

  return (
    <Container sx={{ py: 4 }}>
      <Typography variant="h4" gutterBottom>
        My Lost Items
      </Typography>

      <Typography color="text.secondary" sx={{ mb: 3 }}>
        View and manage the items you have reported as lost.
      </Typography>

      <Box sx={{ mb: 3 }}>
        <Button
          component={RouterLink}
          to="/me/lost-items/create"
          variant="contained"
        >
          Report a Lost Item
        </Button>
      </Box>

      {error && (
        <Alert severity="error" sx={{ mb: 2 }}>
          {error}
        </Alert>
      )}

      {loading ? (
        <Loader message="Loading your lost-item reports..." />
      ) : (
        <AppTable
          columns={columns}
          rows={items}
          getRowId={(row) => row.id}
          emptyMessage="You haven't reported any lost items yet."
        />
      )}
    </Container>
  );
}
