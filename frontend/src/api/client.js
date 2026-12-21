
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
    token = await refreshAccessToken();
    response = await sendRequest(token);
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

export async function verifyStudentEmailOTP(email, code) {
  return apiRequest("/accounts/verify-email-otp/", {
    method: "POST",
    auth: false,
    body: {
      email,
      code,
    },
  });
}

/* =========================================
   PASSWORD RESET AND RECOVERY
========================================= */

export async function requestPasswordReset(email) {
  return apiRequest("/accounts/password-reset/", {
    method: "POST",
    auth: false,
    body: { email },
  });
}

export async function confirmPasswordReset({
  uid,
  token,
  password,
  password_confirm,
}) {
  return apiRequest("/accounts/password-reset/confirm/", {
    method: "POST",
    auth: false,
    body: {
      uid,
      token,
      password,
      password_confirm,
    },
  });
}

/* =========================================
   STUDENT LOGIN
========================================= */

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

export async function getStudentProfile() {
  return getStudentDetails();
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

export async function submitExamination(attemptId) {
  return apiRequest(`/examinations/attempts/${attemptId}/submit/`, {
    method: "POST",
  });
}

/* =========================================
   VIDEO SUBMISSION API
========================================= */

// Student video submissions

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

// Student AI assessment results

export async function getVideoAssessment(submissionId) {
  return apiRequest(
    `/submissions/${submissionId}/assessment/`
  );
}

// Administrator video submission management

export async function getAdminVideoSubmissions(submissionStatus = "") {
  const query = submissionStatus
    ? `?status=${encodeURIComponent(submissionStatus)}`
    : "";

  return apiRequest(`/submissions/admin/submissions/${query}`);
}

// Prepare an AI assessment for a submitted video

export async function prepareAIVideoAssessment(submissionId) {
  return apiRequest(
    `/submissions/admin/submissions/${submissionId}/prepare-ai/`,
    {
      method: "POST",
    }
  );
}

// Record an AI assessment provider's result

export async function recordAIVideoAssessment(
  submissionId,
  assessmentData
) {
  return apiRequest(
    `/submissions/admin/submissions/${submissionId}/ai-result/`,
    {
      method: "POST",
      body: assessmentData,
    }
  );
}

// Administrator human review

export async function reviewVideoSubmission(
  submissionId,
  decision,
  feedback = ""
) {
  return apiRequest(
    `/submissions/admin/submissions/${submissionId}/review/`,
    {
      method: "POST",
      body: {
        decision,
        feedback,
      },
    }
  );
}

// Administrator video review history

export async function getVideoReviewLogs(submissionId) {
  return apiRequest(
    `/submissions/admin/submissions/${submissionId}/review-logs/`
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
   YOUNG CREATORS LEADERBOARDS
========================================= */

// Young Creators Sales Champions

export async function getCreatorsLeaderboard() {
  return apiRequest("/products/leaderboard/", {
    auth: false,
  });
}

// Academic Examination Champions

export async function getAcademicLeaderboard() {
  return apiRequest("/results/leaderboard/", {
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

/* =========================================
   RESULTS AND PRIZE CENTRE
========================================= */

export async function getMyExaminationResults() {
  return apiRequest("/results/");
}

export async function getPrizeCategories() {
  return apiRequest("/prizes/categories/");
}

export async function getAvailablePrizes() {
  return apiRequest("/prizes/");
}

export async function getEligiblePrizes(examinationResultId) {
  return apiRequest(
    `/prizes/eligible/?examination_result_id=${encodeURIComponent(
      examinationResultId
    )}`
  );
}

export async function getMyPrizeRedemptions() {
  return apiRequest("/prizes/redemptions/");
}

export async function requestPrize(prizeId, examinationResultId) {
  return apiRequest("/prizes/redemptions/", {
    method: "POST",
    body: {
      prize_id: prizeId,
      examination_result_id: examinationResultId,
    },
  });
}

export async function cancelPrizeRedemption(redemptionId) {
  return apiRequest(
    `/prizes/redemptions/${redemptionId}/cancel/`,
    {
      method: "POST",
    }
  );
}

/* =========================================
   YOUNG CREATORS STUDIO — FLUTTERWAVE PAYMENTS
========================================= */

export async function initializeProductCheckout({
  product_id,
  quantity = 1,
  checkout_currency = "NGN",
  idempotency_key = crypto.randomUUID(),
}) {
  return apiRequest("/products/payments/checkout/", {
    method: "POST",
    body: {
      product_id,
      quantity,
      checkout_currency,
      idempotency_key,
    },
  });
}

export async function getPaymentStatus(reference) {
  return apiRequest(
    `/products/payments/${encodeURIComponent(reference)}/`
  );
}

export async function verifyProductPayment(
  reference,
  provider_transaction_id
) {
  return apiRequest("/products/payments/verify/", {
    method: "POST",
    body: {
      reference,
      provider_transaction_id: String(provider_transaction_id),
    },
  });
}

/* =========================================
   ADMIN EXAMINATION WORKSPACE
========================================= */

// Examination management

export async function getAdminExaminations(filters = {}) {
  const query = new URLSearchParams(filters).toString();

  return apiRequest(
    `/examinations/admin/examinations/${query ? `?${query}` : ""}`
  );
}

export async function createAdminExamination(examinationData) {
  return apiRequest("/examinations/admin/examinations/", {
    method: "POST",
    body: examinationData,
  });
}

export async function updateAdminExamination(
  examinationId,
  examinationData
) {
  return apiRequest(
    `/examinations/admin/examinations/${examinationId}/`,
    {
      method: "PATCH",
      body: examinationData,
    }
  );
}

export async function deleteAdminExamination(examinationId) {
  return apiRequest(
    `/examinations/admin/examinations/${examinationId}/`,
    {
      method: "DELETE",
    }
  );
}

// Question bank

export async function getAdminQuestions(filters = {}) {
  const query = new URLSearchParams(filters).toString();

  return apiRequest(
    `/examinations/admin/questions/${query ? `?${query}` : ""}`
  );
}

export async function createAdminQuestion(questionData) {
  return apiRequest("/examinations/admin/questions/", {
    method: "POST",
    body: questionData,
  });
}

export async function updateAdminQuestion(questionId, questionData) {
  return apiRequest(
    `/examinations/admin/questions/${questionId}/`,
    {
      method: "PATCH",
      body: questionData,
    }
  );
}

export async function deleteAdminQuestion(questionId) {
  return apiRequest(
    `/examinations/admin/questions/${questionId}/`,
    {
      method: "DELETE",
    }
  );
}

// Answer option management

export async function getAdminAnswerOptions(questionId = "") {
  const query = questionId
    ? `?question=${encodeURIComponent(questionId)}`
    : "";

  return apiRequest(`/examinations/admin/options/${query}`);
}

export async function createAdminAnswerOption(optionData) {
  return apiRequest("/examinations/admin/options/", {
    method: "POST",
    body: optionData,
  });
}

export async function updateAdminAnswerOption(optionId, optionData) {
  return apiRequest(
    `/examinations/admin/options/${optionId}/`,
    {
      method: "PATCH",
      body: optionData,
    }
  );
}

export async function deleteAdminAnswerOption(optionId) {
  return apiRequest(
    `/examinations/admin/options/${optionId}/`,
    {
      method: "DELETE",
    }
  );
}

// Student examination monitoring

export async function getAdminExaminationAttempts(filters = {}) {
  const query = new URLSearchParams(filters).toString();

  return apiRequest(
    `/examinations/admin/attempts/${query ? `?${query}` : ""}`
  );
}

/* =========================================
   AI VIDEO ASSESSMENT
========================================= */

export async function runAIVideoAssessment(submissionId) {
  return apiRequest(
    `/submissions/admin/submissions/${submissionId}/run-ai/`,
    {
      method: "POST",
    }
  );
}

/* =========================================
   BEARILLY CERTIFICATES
========================================= */

export async function getAdminCertificates(filters = {}) {
  const query = new URLSearchParams(filters).toString();

  return apiRequest(
    `/certificates/${query ? `?${query}` : ""}`
  );
}

export async function approveCertificate(certificateId) {
  return apiRequest(`/certificates/${certificateId}/approve/`, {
    method: "POST",
  });
}

export async function rejectCertificate(certificateId, reason) {
  return apiRequest(`/certificates/${certificateId}/reject/`, {
    method: "POST",
    body: { reason },
  });
}

export async function getMyCertificates() {
  return apiRequest("/certificates/my/");
}

export async function verifyCertificate(reference) {
  return apiRequest(`/certificates/verify/${reference}/`, {
    auth: false,
  });
}

export async function downloadMyCertificate(certificateId) {
  async function sendRequest(token) {
    const headers = {};

    if (token) {
      headers.Authorization = `Bearer ${token}`;
    }

    return fetch(
      `${API_BASE_URL}/certificates/my/${certificateId}/download/`,
      { method: "GET", headers }
    );
  }

  let token = getAccessToken();
  let response = await sendRequest(token);

  if (response.status === 401) {
    token = await refreshAccessToken();
    response = await sendRequest(token);
  }

  if (!response.ok) {
    const data = await response.json().catch(() => null);
    throw new Error(
      extractError(data) || "Certificate download failed."
    );
  }

  return response.blob();
}

export async function getEligibleCertificateResults() {
  return apiRequest("/certificates/eligible-results/");
}

export async function createCompletionCertificate(examinationResultId) {
  return apiRequest("/certificates/create/", {
    method: "POST",
    body: {
      examination_result_id: examinationResultId,
    },
  });
}
