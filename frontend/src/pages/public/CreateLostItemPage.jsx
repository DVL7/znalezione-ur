import { useState } from "react";

import {
  Container,
  Typography,
  TextField,
  Button,
  Box,
  Alert,
} from "@mui/material";

import { useNavigate } from "react-router-dom";
import { useFormSettings } from "../../context/FormSettingsContext";
import AppButton from "../../components/AppButton";
import { createLostItem } from "../../api/items";

export default function CreateLostItemPage() {
  const navigate = useNavigate();
  const { noValidate } = useFormSettings();

  const [formData, setFormData] = useState({
    title: "",
    description: "",
    lost_at: "",
    location: "",
    image: null,
  });

  const [errors, setErrors] = useState({});
  const [loading, setLoading] = useState(false);

  function handleChange(event) {
    const { name, value } = event.target;

    setFormData((previous) => ({
      ...previous,
      [name]: value,
    }));
  }

  function handleImageChange(event) {
    const file = event.target.files?.[0] || null;

    setFormData((previous) => ({
      ...previous,
      image: file,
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

    setLoading(true);
    setErrors({});

    try {
      const submissionData = new FormData();

      submissionData.append("title", formData.title);
      submissionData.append("description", formData.description);
      submissionData.append("lost_at", formData.lost_at);
      submissionData.append("location", formData.location);

      if (formData.image) {
        submissionData.append("image", formData.image);
      }

      await createLostItem(submissionData);

      navigate("/me/lost-items");
    } catch (error) {
      const serverErrors = error.response?.data?.errors;

      if (serverErrors) {
        setErrors({
          title: serverErrors.title?.[0] || "",
          description: serverErrors.description?.[0] || "",
          lost_at: serverErrors.lost_at?.[0] || "",
          location: serverErrors.location?.[0] || "",
          general: error.response?.data?.message || "",
        });
      } else {
        setErrors({
          general:
            error.userMessage ||
            error.response?.data?.message ||
            "Could not submit your lost-item report.",
        });
      }
    } finally {
      setLoading(false);
    }
  }

  return (
    <Container maxWidth="sm" sx={{ py: 4 }}>
      <Typography variant="h4" gutterBottom>
        Report a Lost Item
      </Typography>

      <Typography color="text.secondary" sx={{ mb: 3 }}>
        Enter the details of the item you lost.
      </Typography>

      {errors.general && (
        <Alert severity="error" sx={{ mb: 2 }}>
          {errors.general}
        </Alert>
      )}

      <Box component="form" onSubmit={handleSubmit} noValidate={noValidate}>
        <TextField
          fullWidth
          label="Item title"
          name="title"
          value={formData.title}
          onChange={handleChange}
          error={Boolean(errors.title)}
          helperText={errors.title}
          margin="normal"
        />

        <TextField
          fullWidth
          multiline
          minRows={3}
          label="Description"
          name="description"
          value={formData.description}
          onChange={handleChange}
          error={Boolean(errors.description)}
          helperText={errors.description}
          margin="normal"
        />

        <TextField
          fullWidth
          type="date"
          label="Date lost"
          name="lost_at"
          value={formData.lost_at}
          onChange={handleChange}
          error={Boolean(errors.lost_at)}
          helperText={errors.lost_at}
          slotProps={{ inputLabel: { shrink: true } }}
          margin="normal"
        />

        <TextField
          fullWidth
          label="Location where it was lost"
          name="location"
          value={formData.location}
          onChange={handleChange}
          error={Boolean(errors.location)}
          helperText={errors.location}
          margin="normal"
        />

        <Box sx={{ mt: 2 }}>
          <Typography variant="subtitle1" gutterBottom>
            Item photograph (optional)
          </Typography>

          <Button component="label" variant="outlined">
            Choose image
            <input
              hidden
              type="file"
              accept="image/jpeg,image/png,image/webp"
              onChange={handleImageChange}
            />
          </Button>

          {formData.image && (
            <Typography variant="body2" sx={{ mt: 1 }}>
              Selected: {formData.image.name}
            </Typography>
          )}
        </Box>

        <AppButton
          type="submit"
          loading={loading}
          disabled={loading}
          fullWidth
          sx={{ mt: 3 }}
        >
          Submit Lost Item Report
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
