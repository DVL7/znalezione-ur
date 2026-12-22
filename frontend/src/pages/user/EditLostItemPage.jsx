import { useEffect, useState } from "react";
import {
  Container,
  Typography,
  TextField,
  Button,
  Alert,
  Box,
} from "@mui/material";

import { useNavigate, useParams } from "react-router-dom";
import { useFormSettings } from "../../context/FormSettingsContext";
import AppButton from "../../components/AppButton";

import { getMyLostItem, updateLostItem } from "../../api/items";

import Loader from "../../components/Loader";

export default function EditLostItemPage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const { noValidate } = useFormSettings();

  const [formData, setFormData] = useState({
    title: "",
    description: "",
    lost_at: "",
    location: "",
  });

  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [errors, setErrors] = useState({});

  useEffect(() => {
    async function loadItem() {
      try {
        const result = await getMyLostItem(id);
        const item = result.item ?? result;

        setFormData({
          title: item.title || "",
          description: item.description || "",
          lost_at: item.lost_at ? item.lost_at.slice(0, 10) : "",
          location: item.location || "",
        });
      } catch (err) {
        setError(err.response?.data?.message || "Could not load this report.");
      } finally {
        setLoading(false);
      }
    }

    loadItem();
  }, [id]);

  function handleChange(event) {
    const { name, value } = event.target;

    setFormData((previous) => ({
      ...previous,
      [name]: value,
    }));
  }

  function validateForm() {
    const newErrors = {};

    if (!formData.title.trim()) {
      newErrors.title = "Item title is required.";
    }

    if (!formData.description.trim()) {
      newErrors.description = "Description is required.";
    }

    if (!formData.lost_at) {
      newErrors.lost_at = "Date lost is required.";
    }

    if (!formData.location.trim()) {
      newErrors.location = "Location is required.";
    }

    setErrors(newErrors);

    return Object.keys(newErrors).length === 0;
  }

  async function handleSubmit(event) {
    event.preventDefault();

    if (!validateForm()) return;

    setSaving(true);
    setError("");
    setErrors({});

    try {
      await updateLostItem(id, formData);
      navigate("/me/lost-items");
    } catch (err) {
      const serverErrors = err.response?.data?.errors;

      if (serverErrors) {
        setErrors({
          title: serverErrors.title?.[0] || "",
          description: serverErrors.description?.[0] || "",
          lost_at: serverErrors.lost_at?.[0] || "",
          location: serverErrors.location?.[0] || "",
        });
      } else {
        setError(
          err.response?.data?.message || "Could not update this report.",
        );
      }
    } finally {
      setSaving(false);
    }
  }

  if (loading) {
    return <Loader message="Loading report..." />;
  }

  if (error && !formData.title) {
    return (
      <Container sx={{ py: 4 }}>
        <Alert severity="error">{error}</Alert>
      </Container>
    );
  }

  return (
    <Container maxWidth="sm" sx={{ py: 4 }}>
      <Typography variant="h4" gutterBottom>
        Edit Lost Item
      </Typography>

      {error && (
        <Alert severity="error" sx={{ mb: 2 }}>
          {error}
        </Alert>
      )}

      <Box component="form" onSubmit={handleSubmit} noValidate={noValidate}>
        <TextField
          fullWidth
          margin="normal"
          label="Item title"
          name="title"
          value={formData.title}
          onChange={handleChange}
          error={Boolean(errors.title)}
          helperText={errors.title}
        />

        <TextField
          fullWidth
          multiline
          minRows={3}
          margin="normal"
          label="Description"
          name="description"
          value={formData.description}
          onChange={handleChange}
          error={Boolean(errors.description)}
          helperText={errors.description}
        />

        <TextField
          fullWidth
          type="date"
          margin="normal"
          label="Date lost"
          name="lost_at"
          value={formData.lost_at}
          onChange={handleChange}
          error={Boolean(errors.lost_at)}
          helperText={errors.lost_at}
          slotProps={{ inputLabel: { shrink: true } }}
        />

        <TextField
          fullWidth
          margin="normal"
          label="Location"
          name="location"
          value={formData.location}
          onChange={handleChange}
          error={Boolean(errors.location)}
          helperText={errors.location}
        />

        <AppButton
          type="submit"
          loading={saving}
          disabled={saving}
          fullWidth
          sx={{ mt: 3 }}
        >
          Save Changes
        </AppButton>

        <Button
          fullWidth
          sx={{ mt: 1 }}
          onClick={() => navigate("/me/lost-items")}
        >
          Cancel
        </Button>
      </Box>
    </Container>
  );
}
