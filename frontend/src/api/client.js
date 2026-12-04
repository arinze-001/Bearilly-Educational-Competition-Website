
const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL ||
  "http://127.0.0.1:8000/api/v1";

const ACCESS_TOKEN_KEY = "bearilly_access_token";
const REFRESH_TOKEN_KEY = "bearilly_refresh_token";

/* =========================================
   AUTHENTICATION AND SESSION
========================================= */

export function getAccessToken() {
  return sessionStorage.getItem(ACCESS_TOKEN_KEY);
}

export function saveTokens(data) {
  if (data.access) {
    sessionStorage.setItem(ACCESS_TOKEN_KEY, data.access);
  }

  if (data.refresh) {
    sessionStorage.setItem(REFRESH_TOKEN_KEY, data.refresh);
  }
}

export function logout() {
  sessionStorage.removeItem(ACCESS_TOKEN_KEY);
  sessionStorage.removeItem(REFRESH_TOKEN_KEY);
}

function extractError(data) {
  if (!data) {
    return "The server could not complete your request.";
  }

  if (typeof data === "string") {
    return data;
  }

  if (data.detail) {
    return data.detail;
  }

  return (
    Object.entries(data)
      .map(([field, messages]) => {
        const message = Array.isArray(messages)
          ? messages.join(", ")
          : typeof messages === "string"
            ? messages
            : JSON.stringify(messages);

        return `${field}: ${message}`;
      })
      .join("\n") || "An unexpected error occurred."
  );
}

export async function apiRequest(
  endpoint,
  {
    method = "GET",
    body,
    auth = true,
    headers = {},
  } = {}
) {
  const requestHeaders = { ...headers };

  if (body !== undefined && !(body instanceof FormData)) {
    requestHeaders["Content-Type"] = "application/json";
  }

  const token = getAccessToken();

  if (auth && token) {
    requestHeaders.Authorization = `Bearer ${token}`;
  }

  const response = await fetch(`${API_BASE_URL}${endpoint}`, {
    method,
    headers: requestHeaders,
    body:
      body === undefined
        ? undefined
        : body instanceof FormData
          ? body
          : JSON.stringify(body),
  });

  const data =
    response.status === 204
      ? null
      : await response.json().catch(() => null);

  if (!response.ok) {
    throw new Error(extractError(data));
  }

  return data;
}

/* =========================================
   ACCOUNT AUTHENTICATION
========================================= */

export async function registerStudent(formData) {
  return apiRequest("/accounts/register/", {
    method: "POST",
    auth: false,
    body: formData,
  });
}

export async function loginStudent(username, password) {
  const data = await apiRequest("/accounts/login/", {
    method: "POST",
    auth: false,
    body: { username, password },
  });

  saveTokens(data);
  return data;
}

export async function getStudentProfile() {
  return apiRequest("/accounts/profile/");
}

/* =========================================
   STUDENT PERSONAL PROFILE
========================================= */

export async function getStudentDetails() {
  return apiRequest("/students/profile/");
}

export async function createStudentDetails(profileData) {
  return apiRequest("/students/profile/create/", {
    method: "POST",
    body: profileData,
  });
}

/* =========================================
   COMPETITIONS
========================================= */

export async function getCompetitions() {
  return apiRequest("/competitions/", {
    auth: false,
  });
}

export async function getCompetitionDetails(slug) {
  return apiRequest(
    `/competitions/${encodeURIComponent(slug)}/`,
    { auth: false }
  );
}

export async function getCompetitionCategories() {
  return apiRequest("/competitions/categories/", {
    auth: false,
  });
}

/* =========================================
   STUDENT COMPETITION REGISTRATIONS
========================================= */

export async function getCompetitionRegistrations() {
  return apiRequest("/competitions/registrations/");
}

export async function createCompetitionRegistration(
  competitionId,
  categoryId
) {
  return apiRequest("/competitions/registrations/", {
    method: "POST",
    body: {
      competition: competitionId,
      category: categoryId,
    },
  });
}

export async function getCompetitionRegistration(registrationId) {
  return apiRequest(
    `/competitions/registrations/${registrationId}/`
  );
}

/* =========================================
   TEACHER MANAGEMENT
   Administrator endpoints
========================================= */

export async function getTeachers() {
  return apiRequest("/teachers/");
}

export async function createTeacher(teacherData) {
  return apiRequest("/teachers/", {
    method: "POST",
    body: teacherData,
  });
}

export async function getTeacher(teacherId) {
  return apiRequest(`/teachers/${teacherId}/`);
}

export async function updateTeacher(teacherId, teacherData) {
  return apiRequest(`/teachers/${teacherId}/`, {
    method: "PATCH",
    body: teacherData,
  });
}

/* =========================================
   TEACHER PORTAL
========================================= */

export async function getMyTeacherProfile() {
  return apiRequest("/teachers/my-profile/");
}

export async function updateMyTeacherProfile(profileData) {
  return apiRequest("/teachers/my-profile/", {
    method: "PATCH",
    body: profileData,
  });
}

/* =========================================
   TEACHER ASSIGNMENTS
========================================= */

export async function getTeacherCompetitionAssignments() {
  return apiRequest("/teachers/competition-assignments/");
}

export async function createTeacherCompetitionAssignment(
  teacherId,
  categoryId
) {
  return apiRequest("/teachers/competition-assignments/", {
    method: "POST",
    body: {
      teacher: teacherId,
      category: categoryId,
    },
  });
}

export async function getTeacherExaminationAssignments() {
  return apiRequest("/teachers/examination-assignments/");
}

export async function createTeacherExaminationAssignment(
  teacherId,
  examinationId
) {
  return apiRequest("/teachers/examination-assignments/", {
    method: "POST",
    body: {
      teacher: teacherId,
      examination: examinationId,
    },
  });
}

/* =========================================
   NOTIFICATIONS
========================================= */

export async function getNotifications() {
  return apiRequest("/notifications/");
}

/* =========================================
   EXAMINATION API
========================================= */

export async function getExaminations() {
  return apiRequest("/examinations/");
}

export async function startExamination(examinationId) {
  return apiRequest(`/examinations/${examinationId}/start/`, {
    method: "POST",
  });
}

export async function getExaminationAttempt(attemptId) {
  return apiRequest(`/examinations/attempts/${attemptId}/`);
}

export async function saveExaminationAnswer(
  attemptQuestionId,
  selectedOptionId
) {
  return apiRequest("/examinations/answers/save/", {
    method: "POST",
    body: {
      attempt_question: attemptQuestionId,
      selected_option: selectedOptionId,
    },
  });
}

export async function submitExamination(attemptId) {
  return apiRequest(`/examinations/attempts/${attemptId}/submit/`, {
    method: "POST",
  });
}

/* =========================================
   VIDEO SUBMISSION API
========================================= */

export async function getVideoSubmissions() {
  return apiRequest("/submissions/");
}

export async function createVideoSubmission(formData) {
  return apiRequest("/submissions/", {
    method: "POST",
    body: formData,
  });
}

export async function submitVideoSubmission(submissionId) {
  return apiRequest(`/submissions/${submissionId}/submit/`, {
    method: "POST",
  });
}

export async function getVideoAssessment(submissionId) {
  return apiRequest(
    `/submissions/${submissionId}/assessment/`
  );
}

/* =========================================
   API CONFIGURATION
========================================= */

export { API_BASE_URL };


/* =========================================
   GUARDIAN PORTAL
========================================= */

export async function getMyLinkedStudents() {
  return apiRequest("/students/guardian-portal/students/");
}

export async function getMyLinkedStudent(studentId) {
  return apiRequest(
    `/students/guardian-portal/students/${studentId}/`
  );
}

/* =========================================
   ADMIN GUARDIAN LINK MANAGEMENT
========================================= */

export async function getAdminGuardianLinks() {
  return apiRequest("/students/admin/guardian-links/");
}

export async function createAdminGuardianLink(linkData) {
  return apiRequest("/students/admin/guardian-links/", {
    method: "POST",
    body: linkData,
  });
}

export async function updateAdminGuardianLink(linkId, linkData) {
  return apiRequest(`/students/admin/guardian-links/${linkId}/`, {
    method: "PATCH",
    body: linkData,
  });
}


/* =========================================
   YOUNG CREATORS STUDIO
========================================= */

// Public product categories
export async function getProductCategories() {
  return apiRequest("/products/categories/", {
    auth: false,
  });
}

// Student's submitted products and drafts
export async function getMyProducts() {
  return apiRequest("/products/");
}

// Create a product, including an uploaded image or file.
// Pass FormData so the browser handles multipart encoding.
export async function createStudentProduct(productData) {
  return apiRequest("/products/", {
    method: "POST",
    body: productData,
  });
}

// Retrieve one of the student's own products
export async function getMyProduct(productId) {
  return apiRequest(`/products/${productId}/`);
}

// Submit a draft product for administrator review
export async function submitMyProduct(productId) {
  return apiRequest(`/products/${productId}/submit/`, {
    method: "POST",
  });
}

// Public marketplace
export async function getPublishedProducts(categoryId = "") {
  const query = categoryId
    ? `?category=${encodeURIComponent(categoryId)}`
    : "";

  return apiRequest(`/products/marketplace/${query}`, {
    auth: false,
  });
}

// Public marketplace product details
export async function getPublishedProduct(productId) {
  return apiRequest(`/products/marketplace/${productId}/`, {
    auth: false,
  });
}

/* =========================================
   ADMIN PRODUCT MODERATION
========================================= */

export async function getAdminProducts(productStatus = "") {
  const query = productStatus
    ? `?status=${encodeURIComponent(productStatus)}`
    : "";

  return apiRequest(`/products/admin/products/${query}`);
}

export async function reviewStudentProduct(productId, decision, feedback = "") {
  return apiRequest(`/products/admin/products/${productId}/review/`, {
    method: "POST",
    body: {
      decision,
      feedback,
    },
  });
}

export async function publishStudentProduct(productId) {
  return apiRequest(`/products/admin/products/${productId}/publish/`, {
    method: "POST",
  });
}

export async function archiveStudentProduct(productId) {
  return apiRequest(`/products/admin/products/${productId}/archive/`, {
    method: "POST",
  });
}

