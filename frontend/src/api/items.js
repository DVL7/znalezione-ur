import api from './client';

export async function getFoundItems(params = {}) {
  const response = await api.get('/items/found', {
    params,
    skipAuthRefresh: true,
  });
  

  return response.data;
}

export async function getFoundItem(id) {
  const response = await api.get(`/items/found/${id}`, {
    skipAuthRefresh: true,
  });

  return response.data;
}

export async function getMyLostItems(params = {}) {
  const response = await api.get('/me/lost-items', {
    params,
  });

  return response.data;
}

export async function createLostItem(itemData) {
  const response = await api.post('/me/lost-items', itemData);

  return response.data;
}

export async function updateLostItem(id, itemData) {
  const response = await api.post(
    `/me/lost-items/${id}`,
    {
      ...itemData,
      _method: 'PUT',
    }
  );

  return response.data;
}

export async function deleteLostItem(id) {
  const response = await api.delete(`/me/lost-items/${id}`);

  return response.data;
}

export async function getMyLostItem(id) {
  const response = await api.get(`/me/lost-items/${id}`);

  return response.data;
}