import api, { setAccessToken, clearAccessToken } from "./client";

export async function login(credentials) {
  const response = await api.post("/login", credentials, {
    skipAuthRefresh: true,
  });

  const { access_token, user } = response.data;

  if (!access_token) {
    throw new Error("Login response contains no access token.");
  }

  setAccessToken(access_token);

  return user;
}

export async function logout() {
  try {
    await api.post("/logout");
  } finally {
    clearAccessToken();
  }
}

export async function register(userData) {
  const response = await api.post("/register", userData, {
    skipAuthRefresh: true,
  });

  return response.data;
}

export async function forgotPassword(email) {
  const response = await api.post(
    "/forgot-password",
    { email },
    { skipAuthRefresh: true },
  );

  return response.data;
}

export async function resetPassword(resetData) {
  const response = await api.post("/reset-password", resetData, {
    skipAuthRefresh: true,
  });

  return response.data;
}

export async function getMyProfile() {
  const response = await api.get("/me");
  return response.data;
}

export async function updateMyTheme(theme) {
  const response = await api.patch("/me/preferences", {
    theme,
  });

  return response.data;
}
