
const API_BASE_URL = (
  import.meta.env.VITE_API_URL ||
  import.meta.env.REACT_APP_API_URL ||
  import.meta.env.VITE_API_BASE_URL ||
  "/api/v1"
).replace(/\/+$/, "");

const ACCESS_TOKEN_KEY = "bearilly_access_token";
const REFRESH_TOKEN_KEY = "bearilly_refresh_token";

let refreshPromise = null;

export function getAccessToken() {
  return sessionStorage.getItem(ACCESS_TOKEN_KEY);
}

export function saveTokens(data) {
  if (data.access) sessionStorage.setItem(ACCESS_TOKEN_KEY, data.access);
  if (data.refresh) sessionStorage.setItem(REFRESH_TOKEN_KEY, data.refresh);
}

export function logout() {
  sessionStorage.removeItem(ACCESS_TOKEN_KEY);
  sessionStorage.removeItem(REFRESH_TOKEN_KEY);
}

function messageFromError(value) {
  if (typeof value === "string") return value;
  if (Array.isArray(value)) return value.map(messageFromError).join(", ");
  if (value && typeof value === "object") {
    if ("detail" in value) return messageFromError(value.detail);
    return Object.entries(value)
      .map(([field, messages]) => `${field}: ${messageFromError(messages)}`)
      .join("\n");
  }
  return "";
}

async function readResponse(response) {
  if (response.status === 204) return null;
  return response.json().catch(() => null);
}

async function fetchResponse(url, options) {
  try {
    return await fetch(url, options);
  } catch (error) {
    if (error instanceof TypeError) {
      throw new Error(
        "Cannot connect to the Django API. Check that the backend is running and the API URL is correct."
      );
    }
    throw error;
  }
}

async function refreshAccessToken() {
  const refresh = sessionStorage.getItem(REFRESH_TOKEN_KEY);
  if (!refresh) {
    logout();
    throw new Error("Your session has expired. Please sign in again.");
  }
  if (refreshPromise) return refreshPromise;

  refreshPromise = (async () => {
    try {
      const response = await fetchResponse(
        `${API_BASE_URL}/accounts/token/refresh/`,
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ refresh }),
        }
      );
      const data = await readResponse(response);
      if (!response.ok || !data?.access) {
        throw new Error(
          messageFromError(data) ||
            "Your session has expired. Please sign in again."
        );
      }
      saveTokens(data);
      return data.access;
    } catch (error) {
      logout();
      throw error;
    } finally {
      refreshPromise = null;
    }
  })();

  return refreshPromise;
}

async function request(endpoint, { method = "GET", body, auth = true } = {}) {
  const isFormData = body instanceof FormData;

  async function send(token) {
    const headers = {};
    if (body !== undefined && !isFormData) {
      headers["Content-Type"] = "application/json";
    }
    if (auth && token) headers.Authorization = `Bearer ${token}`;

    return fetchResponse(`${API_BASE_URL}${endpoint}`, {
      method,
      headers,
      body:
        body === undefined
          ? undefined
          : isFormData
            ? body
            : JSON.stringify(body),
    });
  }

  let response = await send(getAccessToken());
  if (response.status === 401 && auth) {
    const token = await refreshAccessToken();
    response = await send(token);
  }

  const data = await readResponse(response);
  if (!response.ok) {
    throw new Error(
      messageFromError(data) || `The server returned an error (${response.status}).`
    );
  }
  return data;
}

async function requestBlob(endpoint) {
  async function send(token) {
    const headers = token ? { Authorization: `Bearer ${token}` } : {};
    return fetchResponse(`${API_BASE_URL}${endpoint}`, { headers });
  }

  let response = await send(getAccessToken());
  if (response.status === 401) {
    response = await send(await refreshAccessToken());
  }
  if (!response.ok) {
    const data = await readResponse(response);
    throw new Error(
      messageFromError(data) || `The server returned an error (${response.status}).`
    );
  }
  return response.blob();
}

export function getAccountProfile() {
  return request("/accounts/profile/");
}

export function updateAccountProfile(data) {
  return request("/accounts/profile/", { method: "PATCH", body: data });
}

export function getProfilePictureBlob() {
  return requestBlob("/accounts/profile/picture/");
}

export async function registerStudent(data) {
  return request("/accounts/register/", {
    method: "POST",
    auth: false,
    body: data,
  });
}

export async function loginStudent(username, password) {
  const data = await request("/accounts/login/", {
    method: "POST",
    auth: false,
    body: { username, password },
  });
  saveTokens(data);
  return data;
}

export function requestPasswordReset(email) {
  return request("/accounts/password-reset/", {
    method: "POST",
    auth: false,
    body: { email },
  });
}

export function confirmPasswordReset(data) {
  return request("/accounts/password-reset/confirm/", {
    method: "POST",
    auth: false,
    body: data,
  });
}

export function getExaminations() {
  return request("/examinations/");
}

export function getExaminationAttempts() {
  return request("/examinations/attempts/");
}

export function submitExamination(examId, answers) {
  return request(`/examinations/${examId}/submit/`, {
    method: "POST",
    body: { answers },
  });
}

// STUDENT CERTIFICATES
export function getMyCertificates() {
  return request("/certificates/my/");
}

export function getMyCertificateBlob(certificateId) {
  return request(`/certificates/my/${certificateId}/download/`)
    .then((data) => data);
}

export function downloadMyCertificateBlob(certificateId) {
  return requestBlob(`/certificates/my/${certificateId}/download/`);
}

export function getCertificateVerificationUrl(reference) {
  return `${API_BASE_URL}/certificates/verify/${encodeURIComponent(reference)}/`;
}

export function getPrizes() {
  return request("/prizes/");
}

export function claimPrize(prizeId) {
  return request(`/prizes/${prizeId}/claim/`, { method: "POST", body: {} });
}

export function getVideoSubmissions() {
  return request("/submissions/");
}

export function createVideoSubmission(formData) {
  return request("/submissions/", { method: "POST", body: formData });
}

export function getPrivateVideoBlob(submissionId) {
  return requestBlob(`/submissions/${submissionId}/video/`);
}

export function getNotifications() {
  return request("/notifications/");
}

export function markNotificationRead(notificationId) {
  return request(`/notifications/${notificationId}/`, {
    method: "PATCH",
    body: { is_read: true },
  });
}

export function getMyProducts() {
  return request("/products/");
}

export function createStudentProduct(data) {
  return request("/products/", { method: "POST", body: data });
}

export function getProductCatalogue() {
  return request("/products/catalogue/");
}

export function supportProduct(productId) {
  return request(`/products/catalogue/${productId}/support/`, {
    method: "POST",
    body: {},
  });
}

export function getMyProductOrderRequests() {
  return request("/products/orders/");
}

export function createProductOrderRequest(productId) {
  return request("/products/orders/", {
    method: "POST",
    body: { product: productId },
  });
}

export function getAdminUsers() {
  return request("/admin/users/");
}

export function updateAdminUser(userId, data) {
  return request(`/admin/users/${userId}/`, {
    method: "PATCH",
    body: data,
  });
}

export function getAdminExams() {
  return request("/admin/exams/");
}

export function createAdminExam(data) {
  return request("/admin/exams/", { method: "POST", body: data });
}

export function getAdminQuestions() {
  return request("/admin/questions/");
}

export function createAdminQuestion(data) {
  return request("/admin/questions/", { method: "POST", body: data });
}

export function getAdminVideos() {
  return request("/admin/videos/");
}

export function updateAdminVideo(videoId, data) {
  return request(`/admin/videos/${videoId}/`, {
    method: "PATCH",
    body: data,
  });
}

export function getAdminProducts() {
  return request("/admin/products/");
}

export function updateAdminProduct(productId, data) {
  return request(`/admin/products/${productId}/`, {
    method: "PATCH",
    body: data,
  });
}

export function getAdminPrizes() {
  return request("/admin/prizes/");
}

export function createAdminPrize(data) {
  return request("/admin/prizes/", { method: "POST", body: data });
}

export function updateAdminPrize(prizeId, data) {
  return request(`/admin/prizes/${prizeId}/`, {
    method: "PATCH",
    body: data,
  });
}

export function deleteAdminPrize(prizeId) {
  return request(`/admin/prizes/${prizeId}/`, { method: "DELETE" });
}

export function getAdminProductOrderRequests() {
  return request("/admin/product-orders/");
}

export function updateAdminProductOrderRequest(orderId, data) {
  return request(`/admin/product-orders/${orderId}/`, {
    method: "PATCH",
    body: data,
  });
}

export function getAdminWinners() {
  return request("/admin/winners/");
}
