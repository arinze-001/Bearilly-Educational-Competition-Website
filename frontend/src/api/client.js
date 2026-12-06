
const API_BASE_URL = (
  import.meta.env.VITE_API_URL ||
  import.meta.env.REACT_APP_API_URL ||
  import.meta.env.VITE_API_BASE_URL ||
  "/api/v1"
).replace(/\/+$/, "");

const ACCESS_TOKEN_KEY = "bearilly_access_token";
const REFRESH_TOKEN_KEY = "bearilly_refresh_token";

let refreshPromise = null;

/* =========================================
   AUTHENTICATION AND SESSION
========================================= */

export function getAccessToken() {
  return sessionStorage.getItem(ACCESS_TOKEN_KEY);
}

export function getRefreshToken() {
  return sessionStorage.getItem(REFRESH_TOKEN_KEY);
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

/* =========================================
   AUTOMATIC JWT ACCESS-TOKEN REFRESH
========================================= */

async function refreshAccessToken() {
  const refreshToken = getRefreshToken();

  if (!refreshToken) {
    logout();
    throw new Error("Your session has expired. Please sign in again.");
  }

  if (refreshPromise) {
    return refreshPromise;
  }

  refreshPromise = (async () => {
    try {
      const response = await fetch(
        `${API_BASE_URL}/accounts/token/refresh/`,
        {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
          },
          body: JSON.stringify({
            refresh: refreshToken,
          }),
        }
      );

      const data = await response.json().catch(() => null);

      if (!response.ok || !data?.access) {
        logout();

        throw new Error(
          extractError(data) ||
            "Your session has expired. Please sign in again."
        );
      }

      saveTokens(data);

      return data.access;
    } catch (error) {
      logout();

      throw new Error(
        error.message ||
          "Unable to renew your session. Please sign in again."
      );
    } finally {
      refreshPromise = null;
    }
  })();

  return refreshPromise;
}

/* =========================================
   API REQUEST HANDLER
   Supports JSON and FormData.
   Automatically retries after token refresh.
========================================= */

export async function apiRequest(
  endpoint,
  {
    method = "GET",
    body,
    auth = true,
    headers = {},
  } = {}
) {
  const isFormData =
    typeof FormData !== "undefined" && body instanceof FormData;

  async function sendRequest(token) {
    const requestHeaders = { ...headers };

    if (body !== undefined && !isFormData) {
      requestHeaders["Content-Type"] = "application/json";
    }

    if (auth && token) {
      requestHeaders.Authorization = `Bearer ${token}`;
    } else {
      delete requestHeaders.Authorization;
    }

    return fetch(`${API_BASE_URL}${endpoint}`, {
      method,
      headers: requestHeaders,
      body:
        body === undefined
          ? undefined
          : isFormData
            ? body
            : JSON.stringify(body),
    });
  }

  let token = getAccessToken();

  let response = await sendRequest(token);

  if (
    response.status === 401 &&
    auth &&
    endpoint !== "/accounts/token/refresh/"
  ) {
    try {
      token = await refreshAccessToken();
      response = await sendRequest(token);
    } catch (error) {
      throw error;
    }
  }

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

/* =========================================
   STUDENT EMAIL VERIFICATION
========================================= */

export async function resendVerificationEmail(email) {
  return apiRequest("/accounts/resend-verification/", {
    method: "POST",
    auth: false,
    body: {
      email,
    },
  });
}

export async function loginStudent(username, password) {
  const data = await apiRequest("/accounts/login/", {
    method: "POST",
    auth: false,
    body: {
      username,
      password,
    },
  });

  saveTokens(data);
  return data;
}

export async function getStudentProfile() {
  return apiRequest("/accounts/profile/");
}

/* =========================================
   SHARED ACCOUNT PROFILE
   Student, Teacher and Guardian
========================================= */

export async function getAccountProfile() {
  return apiRequest("/accounts/profile/");
}

export async function updateAccountProfile(profileData) {
  return apiRequest("/accounts/profile/", {
    method: "PATCH",
    body: profileData,
  });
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
    {
      auth: false,
    }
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

export async function markNotificationRead(notificationId) {
  return apiRequest(`/notifications/${notificationId}/`, {
    method: "PATCH",
    body: { is_read: true },
  });
}

/* =========================================
   EXAMINATION API
========================================= */

export async function getExaminations() {
  return apiRequest("/examinations/");
}

export async function getExaminationAttempts() {
  return apiRequest("/examinations/attempts/");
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

export async function submitExamination(examinationId, answers) {
  return apiRequest(`/examinations/${examinationId}/submit/`, {
    method: "POST",
    body: { answers },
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
  return apiRequest(
    `/students/admin/guardian-links/${linkId}/`,
    {
      method: "PATCH",
      body: linkData,
    }
  );
}

/* =========================================
   YOUNG CREATORS STUDIO
========================================= */

export async function getProductCategories() {
  return apiRequest("/products/categories/", {
    auth: false,
  });
}

export async function getMyProducts() {
  return apiRequest("/products/");
}

export async function createStudentProduct(productData) {
  return apiRequest("/products/", {
    method: "POST",
    body: productData,
  });
}

export async function getMyProduct(productId) {
  return apiRequest(`/products/${productId}/`);
}

export async function submitMyProduct(productId) {
  return apiRequest(`/products/${productId}/submit/`, {
    method: "POST",
  });
}

export async function getPublishedProducts(categoryId = "") {
  const query = categoryId
    ? `?category=${encodeURIComponent(categoryId)}`
    : "";

  return apiRequest(`/products/marketplace/${query}`, {
    auth: false,
  });
}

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

export async function reviewStudentProduct(
  productId,
  decision,
  feedback = ""
) {
  return apiRequest(
    `/products/admin/products/${productId}/review/`,
    {
      method: "POST",
      body: {
        decision,
        feedback,
      },
    }
  );
}

export async function publishStudentProduct(productId) {
  return apiRequest(
    `/products/admin/products/${productId}/publish/`,
    {
      method: "POST",
    }
  );
}

export async function archiveStudentProduct(productId) {
  return apiRequest(
    `/products/admin/products/${productId}/archive/`,
    {
      method: "POST",
    }
  );
}

/* =========================================
   TEACHER QUESTION WORKSPACE
========================================= */

export async function getTeacherQuestionSubmissions() {
  return apiRequest("/teachers/question-submissions/");
}

export async function createTeacherQuestionSubmission(questionData) {
  return apiRequest("/teachers/question-submissions/", {
    method: "POST",
    body: questionData,
  });
}

export async function updateTeacherQuestionSubmission(
  submissionId,
  questionData
) {
  return apiRequest(
    `/teachers/question-submissions/${submissionId}/`,
    {
      method: "PATCH",
      body: questionData,
    }
  );
}

export async function submitTeacherQuestionSubmission(submissionId) {
  return apiRequest(
    `/teachers/question-submissions/${submissionId}/submit/`,
    {
      method: "POST",
    }
  );
}

export async function reviewTeacherQuestionSubmission(
  submissionId,
  decision,
  feedback = ""
) {
  return apiRequest(
    `/teachers/admin/question-submissions/${submissionId}/review/`,
    {
      method: "POST",
      body: {
        decision,
        feedback,
      },
    }
  );
}

/* =========================================
   API CONFIGURATION
========================================= */

export { API_BASE_URL };
