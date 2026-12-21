
import { useEffect, useState } from "react";
import heroImage from "./assets/hero.png";

import Examinations from "./Examinations";
import VideoSubmissions from "./VideoSubmissions";
import TeacherManagement from "./TeacherManagement";
import TeacherQuestionWorkspace from "./TeacherQuestionWorkspace";
import GuardianPortal from "./GuardianPortal";
import ProfilePictureSettings from "./ProfilePictureSettings";
import YoungCreatorsStudio from "./YoungCreatorsStudio";
import PrizeCentre from "./PrizeCentre";
import PaymentReturn from "./PaymentReturn";
import AdminVideoAssessment from "./AdminVideoAssessment";
import AdminCertificates from "./AdminCertificates";
import StudentCertificates from "./StudentCertificates";
import AdminExaminations from "./AdminExaminations";
import BearillyPurpose from "./BearillyPurpose";
import PasswordRecovery from "./PasswordRecovery";
import BearMascot from "./BearMascot";
import StudentDashboard from "./StudentDashboard";

import {
  getAccessToken,
  getAccountProfile,
  getStudentDetails,
  createStudentDetails,
  getCompetitions,
  getCompetitionRegistrations,
  createCompetitionRegistration,
  loginStudent,
  logout,
  registerStudent,
  resendVerificationEmail,
  verifyStudentEmailOTP,
  getMyTeacherProfile,
  getTeacherCompetitionAssignments,
  getTeacherExaminationAssignments,
} from "./api/client";

import "./App.css";
const initialRegisterForm = {
  username: "",
  email: "",
  first_name: "",
  last_name: "",
  phone_number: "",
  password: "",
  password_confirm: "",
};

const initialProfileForm = {
  date_of_birth: "",
  school_name: "",
  school_address: "",
  class_level: "",
  competition_category: "",
  state: "",
  country: "Nigeria",
};

const competitionCategories = [
  { value: "PRIMARY_JUNIOR", label: "Primary Junior (Primary 3-4)" },
  { value: "PRIMARY_SENIOR", label: "Primary Senior (Primary 5-6)" },
  { value: "JUNIOR_SECONDARY", label: "Junior Secondary (JSS 1-3)" },
  { value: "SENIOR_SECONDARY", label: "Senior Secondary (SS1-SS3)" },
];

function formatDateTime(value) {
  if (!value) return "To be announced";

  const date = new Date(value);

  if (Number.isNaN(date.getTime())) return value;

  return new Intl.DateTimeFormat("en-GB", {
    day: "2-digit",
    month: "long",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  }).format(date);
}

function getList(data) {
  return Array.isArray(data) ? data : data?.results || [];
}

/* =========================================
   ACCOUNT ROLE DETECTION
========================================= */

function isAdministrator(account) {
  return (
    account?.role === "ADMIN" ||
    account?.is_staff === true ||
    account?.is_superuser === true
  );
}

function isTeacher(account) {
  return account?.role === "TEACHER";
}

function isGuardian(account) {
  return account?.role === "GUARDIAN";
}

function isStudent(account) {
  return account?.role === "STUDENT";
}

/* =========================================
   MAIN APPLICATION
========================================= */

function App() {
  const [page, setPage] = useState(() => {
    const pathname = window.location.pathname;

    if (pathname === "/payment/return") return "payment-return";
    if (pathname === "/reset-password") return "reset-password";
    if (pathname === "/forgot-password") return "forgot-password";
    if (pathname === "/teacher-dashboard") return "teacher-dashboard";

    return "home";
  });

  /* =========================================
     GLOBAL DARK MODE / LIGHT MODE
  ========================================= */

  const [theme, setTheme] = useState(() => {
    try {
      return localStorage.getItem("bearilly-theme") || "light";
    } catch {
      return "light";
    }
  });

  useEffect(() => {
    try {
      localStorage.setItem("bearilly-theme", theme);
    } catch {
      // Theme remains functional if storage is unavailable.
    }
  }, [theme]);

 const [menuOpen, setMenuOpen] = useState(false);
const [headerVisible, setHeaderVisible] = useState(true);
const [headerScrolled, setHeaderScrolled] = useState(false);
const [sessionReady, setSessionReady] = useState(false);

const [user, setUser] = useState(null);
const [studentDetails, setStudentDetails] = useState(null);

const [teacherProfile, setTeacherProfile] = useState(null);

const [teacherCompetitionAssignments, setTeacherCompetitionAssignments] =
  useState([]);

const [teacherExaminationAssignments, setTeacherExaminationAssignments] =
  useState([]);

const [competitions, setCompetitions] = useState([]);
const [selectedCompetition, setSelectedCompetition] = useState(null);

const [registrations, setRegistrations] = useState([]);
const [selectedCategoryId, setSelectedCategoryId] = useState("");
const [registrationLoading, setRegistrationLoading] = useState(false);

const [loading, setLoading] = useState(false);
const [resendLoading, setResendLoading] = useState(false);
const [verificationLoading, setVerificationLoading] = useState(false);

const [message, setMessage] = useState("");
const [error, setError] = useState("");

const [loginForm, setLoginForm] = useState({
  username: "",
  password: "",
});

const [registerForm, setRegisterForm] = useState(initialRegisterForm);
const [profileForm, setProfileForm] = useState(initialProfileForm);

const [resendEmail, setResendEmail] = useState("");
const [verificationCode, setVerificationCode] = useState("");

  useEffect(() => {
    let previousScrollY = window.scrollY;

    function updateHeader() {
      const currentScrollY = window.scrollY;
      setHeaderScrolled(currentScrollY > 12);

      if (menuOpen || currentScrollY < 80) {
        setHeaderVisible(true);
      } else if (currentScrollY > previousScrollY + 4) {
        setHeaderVisible(false);
      } else if (currentScrollY < previousScrollY - 4) {
        setHeaderVisible(true);
      }

      previousScrollY = currentScrollY;
    }

    window.addEventListener("scroll", updateHeader, { passive: true });
    return () => window.removeEventListener("scroll", updateHeader);
  }, [menuOpen]);

  function clearMessages() {
    setMessage("");
    setError("");
  }

  function isMissingProfileError(err) {
    return /not found|404|does not exist|no studentprofile matches/i.test(
      err.message || ""
    );
  }

  /* =========================================
     STUDENT WORKSPACE
  ========================================= */

  async function fetchStudentDetails() {
    try {
      const details = await getStudentDetails();
      setStudentDetails(details);
      return details;
    } catch (err) {
      if (isMissingProfileError(err)) {
        setStudentDetails(null);
        return null;
      }

      throw err;
    }
  }

  async function loadMyRegistrations() {
    if (!getAccessToken()) {
      setRegistrations([]);
      return [];
    }

    const data = await getCompetitionRegistrations();
    const items = getList(data);

    setRegistrations(items);
    return items;
  }

  /* =========================================
     TEACHER WORKSPACE
  ========================================= */

  async function loadTeacherWorkspace() {
    const [profile, competitionData, examinationData] =
      await Promise.all([
        getMyTeacherProfile(),
        getTeacherCompetitionAssignments(),
        getTeacherExaminationAssignments(),
      ]);

    setTeacherProfile(profile);
    setTeacherCompetitionAssignments(getList(competitionData));
    setTeacherExaminationAssignments(getList(examinationData));

    return profile;
  }

  /* =========================================
     ROLE-BASED DASHBOARD ROUTING
  ========================================= */

  async function openAccountDashboard(account) {
    if (isAdministrator(account)) {
      setStudentDetails(null);
      setTeacherProfile(null);
      setPage("admin-dashboard");
      return;
    }

    if (isTeacher(account)) {
      setStudentDetails(null);
      await loadTeacherWorkspace();
      setPage("teacher-dashboard");
      return;
    }

    if (isGuardian(account)) {
      setStudentDetails(null);
      setTeacherProfile(null);
      setPage("guardian-dashboard");
      return;
    }

    if (!isStudent(account)) {
      throw new Error(
        "This account role does not currently have a supported portal."
      );
    }

    const details = await fetchStudentDetails();

    if (details) {
      setPage("dashboard");

      try {
        await loadMyRegistrations();
      } catch (err) {
        setError(err.message);
      }
    } else {
      setPage("student-profile");
    }
  }

  /*=========================================
     SESSION RESTORATION AND PAGE MEMORY
  ========================================= */

  useEffect(() => {
    async function restoreSession() {
      // Do not restore a logged-in session over password recovery pages.
      if (
        window.location.pathname === "/reset-password" ||
        window.location.pathname === "/forgot-password" ||
        page === "forgot-password" ||
        page === "reset-password"
      ) {
        setSessionReady(true);
        return;
      }

      if (!getAccessToken()) {
        if (window.location.pathname === "/teacher-dashboard") {
          window.history.replaceState({}, "", "/");
          setPage("login");
        }

        setSessionReady(true);
        return;
      }

      try {
        const savedPage = sessionStorage.getItem(
          "bearilly_current_page"
        );

        const savedCompetitionData = sessionStorage.getItem(
          "bearilly_selected_competition"
        );

        let savedCompetition = null;

        if (savedCompetitionData) {
          try {
            savedCompetition = JSON.parse(savedCompetitionData);

            if (
              savedCompetition &&
              typeof savedCompetition === "object"
            ) {
              setSelectedCompetition(savedCompetition);
            } else {
              savedCompetition = null;
            }
          } catch {
            savedCompetition = null;
          }
        }

        const account = await getAccountProfile();

        setUser(account);

        await openAccountDashboard(account);

        // Only teacher accounts are allowed to remain on this URL.
        if (
          window.location.pathname === "/teacher-dashboard" &&
          !isTeacher(account)
        ) {
          window.history.replaceState({}, "", "/");
        }

        let allowedPages = [];

        if (isAdministrator(account)) {
          allowedPages = [
            "admin-dashboard",
            "teacher-management",
            "admin-video-assessment",
            "admin-examinations",
            "certificates-admin",
            "young-creators",
          ];
        } else if (isTeacher(account)) {
          allowedPages = ["teacher-dashboard"];
        } else if (isGuardian(account)) {
          allowedPages = ["guardian-dashboard"];
        } else if (isStudent(account)) {
          allowedPages = [
            "dashboard",
            "prize-centre",
            "student-profile",
            "competitions",
            "competition-details",
            "examinations",
            "video-submissions",
            "young-creators",
          ];
        }

        if (
          page !== "payment-return" &&
          savedPage &&
          allowedPages.includes(savedPage)
        ) {
          if (
            savedPage === "competition-details" &&
            !savedCompetition
          ) {
            setPage("competitions");
            loadCompetitions();
          } else {
            setPage(savedPage);

            if (savedPage === "competitions") {
              loadCompetitions();
            }

            if (
              savedPage === "competition-details" &&
              isStudent(account)
            ) {
              loadMyRegistrations().catch((err) => {
                setError(err.message);
              });
            }
          }
        }
      } catch (err) {
        logout();

        sessionStorage.removeItem("bearilly_current_page");
        sessionStorage.removeItem("bearilly_selected_competition");

        setUser(null);
        setStudentDetails(null);
        setTeacherProfile(null);

        if (window.location.pathname === "/teacher-dashboard") {
          window.history.replaceState({}, "", "/");
          setPage("login");
        }

        setError(
          err.message ||
            "Your session has expired. Please sign in again."
        );
      } finally {
        setSessionReady(true);
      }
    }

    restoreSession();
  }, []);

  /* =========================================
     BROWSER BACK / FORWARD NAVIGATION
  ========================================= */

  useEffect(() => {
    async function handlePopState() {
      const pathname = window.location.pathname;

      if (pathname === "/teacher-dashboard") {
        if (!getAccessToken()) {
          window.history.replaceState({}, "", "/");
          setPage("login");
          return;
        }

        if (isTeacher(user)) {
          clearMessages();
          setPage("teacher-dashboard");

          try {
            await loadTeacherWorkspace();
          } catch (err) {
            setError(err.message);
          }

          return;
        }

        if (user) {
          try {
            await openAccountDashboard(user);
            window.history.replaceState({}, "", "/");
          } catch (err) {
            setError(err.message);
            setPage("login");
            window.history.replaceState({}, "", "/");
          }

          return;
        }

        // Session restoration may still be in progress.
        setPage("login");
        return;
      }

      if (pathname === "/payment/return") {
        setPage("payment-return");
        return;
      }

      if (pathname === "/forgot-password") {
        setPage("forgot-password");
        return;
      }

      if (pathname === "/reset-password") {
        setPage("reset-password");
        return;
      }

      if (page === "teacher-dashboard") {
        setPage("home");
      }
    }

    window.addEventListener("popstate", handlePopState);

    return () => {
      window.removeEventListener("popstate", handlePopState);
    };
  }, [user, page]);

  /* =========================================
     SAVE CURRENT PAGE AND SELECTION
  ========================================= */

  useEffect(() => {
    if (
      !sessionReady ||
      !getAccessToken() ||
      page === "forgot-password" ||
      page === "reset-password"
    ) {
      return;
    }

    sessionStorage.setItem("bearilly_current_page", page);

    if (selectedCompetition) {
      sessionStorage.setItem(
        "bearilly_selected_competition",
        JSON.stringify(selectedCompetition)
      );
    } else {
      sessionStorage.removeItem("bearilly_selected_competition");
    }
  }, [page, selectedCompetition, sessionReady]);

  /* =========================================
     NAVIGATION
  ========================================= */

  function navigate(destination) {
    clearMessages();

    if (destination === "teacher-dashboard") {
      if (!getAccessToken() || !isTeacher(user)) {
        if (window.location.pathname === "/teacher-dashboard") {
          window.history.replaceState({}, "", "/");
        }

        setError("Please sign in with an authorized teacher account.");
        setPage("login");
        setMenuOpen(false);
        return;
      }

      if (window.location.pathname !== "/teacher-dashboard") {
        window.history.pushState({}, "", "/teacher-dashboard");
      }
    } else if (window.location.pathname === "/teacher-dashboard") {
      window.history.replaceState({}, "", "/");
    }

    setPage(destination);
    setMenuOpen(false);

    if (destination === "competitions") {
      loadCompetitions();
    }

    if (
      destination === "dashboard" &&
      getAccessToken() &&
      isStudent(user)
    ) {
      loadMyRegistrations().catch((err) => setError(err.message));
    }

    if (destination === "teacher-dashboard" && getAccessToken()) {
      loadTeacherWorkspace().catch((err) => setError(err.message));
    }
  }

  /* =========================================
     FORM HELPERS
  ========================================= */

  function updateRegister(field, value) {
    setRegisterForm((previous) => ({
      ...previous,
      [field]: value,
    }));
  }

  function updateLogin(field, value) {
    setLoginForm((previous) => ({
      ...previous,
      [field]: value,
    }));
  }

  function updateProfile(field, value) {
    setProfileForm((previous) => ({
      ...previous,
      [field]: value,
    }));
  }

  /* =========================================
     STUDENT REGISTRATION
  ========================================= */

  async function handleRegister(event) {
    event.preventDefault();
    clearMessages();
    setLoading(true);

    try {
      const registeredEmail = registerForm.email.trim();

      const result = await registerStudent(registerForm);

      setResendEmail(registeredEmail);

      setRegisterForm({ ...initialRegisterForm });

      setMessage(
        result?.message ||
          (result?.email_sent
            ? "Your account has been created. Please check your email and verify your address."
            : "Your account has been created, but the verification email could not be sent. Please request another verification email.")
      );

      setPage("email-verification");
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  /* =========================================
     RESEND STUDENT VERIFICATION EMAIL
  ========================================= */

  async function handleRegister(event) {
  event.preventDefault();
  clearMessages();
  setLoading(true);

  try {
    const registeredEmail = registerForm.email.trim();
    const result = await registerStudent(registerForm);

    setResendEmail(registeredEmail);
    setVerificationCode("");
    setRegisterForm({ ...initialRegisterForm });

    setMessage(
      result?.message ||
        (result?.email_sent
          ? "Your account has been created. Enter the six-digit code sent to your email."
          : "Your account has been created, but the code could not be sent. Please request another code.")
    );

    setPage("email-verification");
  } catch (err) {
    setError(err.message);
  } finally {
    setLoading(false);
  }
}

async function handleVerifyEmailOTP(event) {
  event.preventDefault();
  clearMessages();

  const email = resendEmail.trim();
  const code = verificationCode.trim();

  if (!email) {
    setError("Please enter your registered email address.");
    return;
  }

  if (!/^\d{6}$/.test(code)) {
    setError("Please enter a valid six-digit verification code.");
    return;
  }

  setVerificationLoading(true);

  try {
    const result = await verifyStudentEmailOTP(email, code);

    setVerificationCode("");
    setMessage(
      result?.message ||
        "Your email has been verified successfully. You can now sign in."
    );
    setPage("login");
  } catch (err) {
    setError(err.message);
  } finally {
    setVerificationLoading(false);
  }
}

async function handleResendVerification(event) {
  event.preventDefault();
  clearMessages();

  const email = resendEmail.trim();

  if (!email) {
    setError("Please enter the email address used to register.");
    return;
  }

  setResendLoading(true);

  try {
    const result = await resendVerificationEmail(email);
    setVerificationCode("");

    setMessage(
      result?.message ||
        "If an unverified student account exists for that email address, a new verification code will be sent."
    );
  } catch (err) {
    setError(err.message);
  } finally {
    setResendLoading(false);
  }
}

  /* =========================================
     SHARED ACCOUNT LOGIN
  ========================================= */

  async function handleLogin(event) {
    event.preventDefault();
    clearMessages();
    setLoading(true);

    try {
      await loginStudent(loginForm.username, loginForm.password);

      const account = await getAccountProfile();
      setUser(account);

      setLoginForm({
        username: "",
        password: "",
      });

      if (isAdministrator(account)) {
        setStudentDetails(null);
        setTeacherProfile(null);
        setPage("admin-dashboard");
        setMessage("Welcome to the BEARILLY Administration Portal.");
      } else if (isTeacher(account)) {
        setStudentDetails(null);
        await loadTeacherWorkspace();

        if (window.location.pathname !== "/teacher-dashboard") {
          window.history.pushState({}, "", "/teacher-dashboard");
        }

        setPage("teacher-dashboard");
        setMessage("Welcome to your BEARILLY Teacher Portal.");
      } else if (isGuardian(account)) {
        setStudentDetails(null);
        setTeacherProfile(null);

        setPage("guardian-dashboard");
        setMessage("Welcome to your BEARILLY Guardian Portal.");
      } else if (isStudent(account)) {
        const details = await fetchStudentDetails();

        if (details) {
          await loadMyRegistrations();

          if (selectedCompetition) {
            setPage("competition-details");

            setMessage(
              `Welcome back! You can now register for ${selectedCompetition.name}.`
            );
          } else {
            setPage("dashboard");
            setMessage("Welcome to your BEARILLY student dashboard.");
          }
        } else {
          setPage("student-profile");

          setMessage(
            selectedCompetition
              ? "Please complete your student profile before registering for your selected competition."
              : "Welcome to BEARILLY. Please complete your student profile to continue."
          );
        }
      } else {
        throw new Error(
          "This account role does not currently have a supported portal."
        );
      }
    } catch (err) {
      logout();

      setUser(null);
      setStudentDetails(null);
      setTeacherProfile(null);
      setTeacherCompetitionAssignments([]);
      setTeacherExaminationAssignments([]);

      if (window.location.pathname === "/teacher-dashboard") {
        window.history.replaceState({}, "", "/");
      }

      setPage("login");
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  /* =========================================
     CREATE STUDENT PROFILE
  ========================================= */

  async function handleCreateStudentProfile(event) {
    event.preventDefault();
    clearMessages();
    setLoading(true);

    try {
      const profileData = {
        ...profileForm,
        date_of_birth: profileForm.date_of_birth || null,
      };

      const createdProfile = await createStudentDetails(profileData);

      setStudentDetails(createdProfile);
      setProfileForm({ ...initialProfileForm });

      if (selectedCompetition) {
        try {
          await loadMyRegistrations();
        } catch (err) {
          setError(err.message);
        }

        setPage("competition-details");

        setMessage(
          "Your profile has been created. You can now register for your selected competition."
        );
      } else {
        setPage("dashboard");
        setMessage("Your student profile has been created successfully.");
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  /* =========================================
     COMPETITIONS
  ========================================= */

  async function loadCompetitions() {
    setLoading(true);
    clearMessages();

    try {
      const data = await getCompetitions();
      setCompetitions(getList(data));
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  async function openCompetition(competition) {
    clearMessages();

    setSelectedCompetition(competition);
    setSelectedCategoryId("");
    setPage("competition-details");

    if (getAccessToken() && isStudent(user)) {
      try {
        await loadMyRegistrations();
      } catch (err) {
        setError(err.message);
      }
    } else {
      setRegistrations([]);
    }
  }

  function returnToCompetitions() {
    clearMessages();
    setPage("competitions");
  }

  /* =========================================
     COMPETITION REGISTRATION
  ========================================= */

  async function handleCompetitionRegistration(event) {
    event.preventDefault();
    clearMessages();

    if (!getAccessToken() || !user) {
      setError("Please log in before registering for a competition.");
      setPage("login");
      return;
    }

    if (!isStudent(user)) {
      setError("Only student accounts can register for competitions.");
      return;
    }

    if (!studentDetails) {
      setError("Please complete your student profile before registering.");
      setPage("student-profile");
      return;
    }

    if (!selectedCompetition || !selectedCategoryId) {
      setError("Please select an eligible competition category.");
      return;
    }

    setRegistrationLoading(true);

    try {
      const result = await createCompetitionRegistration(
        selectedCompetition.id,
        Number(selectedCategoryId)
      );

      setRegistrations((previous) => [
        result,
        ...previous.filter((item) => item.id !== result.id),
      ]);

      setSelectedCategoryId("");

      setMessage(
        "Your competition registration has been submitted successfully."
      );
    } catch (err) {
      setError(err.message);

      try {
        await loadMyRegistrations();
      } catch {
        // Preserve the original registration error.
      }
    } finally {
      setRegistrationLoading(false);
    }
  }

  /* =========================================
     LOGOUT
  ========================================= */

  function handleLogout() {
    logout();

    sessionStorage.removeItem("bearilly_current_page");
    sessionStorage.removeItem("bearilly_selected_competition");

    if (window.location.pathname === "/teacher-dashboard") {
      window.history.replaceState({}, "", "/");
    }

    setUser(null);
    setStudentDetails(null);
    setTeacherProfile(null);

    setTeacherCompetitionAssignments([]);
    setTeacherExaminationAssignments([]);

    setRegistrations([]);
    setSelectedCompetition(null);
    setSelectedCategoryId("");

    setPage("home");
    setProfileForm({ ...initialProfileForm });

    setMessage("You have been logged out successfully.");
    setError("");
  }

  /* =========================================
     DISPLAY VALUES
  ========================================= */

  const accountName =
    user?.first_name ||
    user?.username ||
    (isAdministrator(user)
      ? "Administrator"
      : isGuardian(user)
        ? "Guardian"
        : "User");

  const studentName = accountName;

  const currentRegistration = registrations.find(
    (registration) =>
      Number(registration.competition) ===
      Number(selectedCompetition?.id)
  );

  const availableCompetitionCategories =
    selectedCompetition?.categories?.filter(
      (category) => category.is_active
    ) || [];

  /* =========================================
     APPLICATION RENDER
  ========================================= */

  return (
    <div className="bearilly-app" data-theme={theme}>
      <header
        className={`site-header${headerVisible ? "" : " is-hidden"}${
          headerScrolled ? " is-scrolled" : ""
        }`}
      >
        <a
          className="brand"
          href="#"
          onClick={(event) => {
            event.preventDefault();
            setMenuOpen(false);
            navigate("home");
          }}
        >
          <span className="brand-bear" role="img" aria-label="Bear">
            🐻
          </span>
          <span>
            <strong>BEARILLY</strong>
            <small>EDUCATIONAL COMPETITION</small>
          </span>
        </a>

        <div className="header-actions">
          <button
            type="button"
            className="theme-toggle"
            onClick={() =>
              setTheme((current) =>
                current === "dark" ? "light" : "dark"
              )
            }
            aria-label={`Switch to ${theme === "dark" ? "light" : "dark"} mode`}
            title={`Switch to ${theme === "dark" ? "light" : "dark"} mode`}
          >
            <svg
              className="theme-icon"
              viewBox="0 0 24 24"
              aria-hidden="true"
            >
              {theme === "dark" ? (
                <path d="M12 3a7 7 0 1 0 9 9 9 9 0 1 1-9-9Z" />
              ) : (
                <path d="M12 3v2m0 14v2M5.64 5.64l1.42 1.42m9.88 9.88 1.42 1.42M3 12h2m14 0h2M5.64 18.36l1.42-1.42m9.88-9.88 1.42-1.42M16 12a4 4 0 1 1-8 0 4 4 0 0 1 8 0Z" />
              )}
            </svg>
            <span>{theme === "dark" ? "Light Mode" : "Dark Mode"}</span>
          </button>

          {user ? (
            <button
              type="button"
              className="button button-outline"
              onClick={handleLogout}
            >
              Sign Out
            </button>
          ) : (
            <>
              <button
                type="button"
                className="button button-outline"
                onClick={() => navigate("login")}
              >
                Log In
              </button>
              <button
                type="button"
                className="button button-primary"
                onClick={() => navigate("register")}
              >
                Register
              </button>
            </>
          )}
        </div>

        {user && (
          <button
            type="button"
            className="mobile-menu-button"
            onClick={() => setMenuOpen(true)}
            aria-label="Open navigation menu"
            aria-expanded={menuOpen}
          >
            <span></span>
            <span></span>
            <span></span>
          </button>
        )}
      </header>

      {menuOpen && (
        <div
          className="drawer-backdrop"
          onClick={() => setMenuOpen(false)}
        >
          <aside
            className="navigation-drawer"
            onClick={(event) => event.stopPropagation()}
            aria-label="Mobile navigation"
          >
            <div className="drawer-header">
              <div className="drawer-brand">
                <img src={heroImage} alt="" />
                <strong>BEARILLY</strong>
              </div>

              <button
                type="button"
                className="drawer-close"
                onClick={() => setMenuOpen(false)}
                aria-label="Close navigation menu"
              >
                x
              </button>
            </div>

            <nav className="drawer-links">
              <button
                type="button"
                onClick={() => {
                  setMenuOpen(false);
                  navigate("home");
                }}
              >
                Home
              </button>

              <button
                type="button"
                onClick={() => {
                  setMenuOpen(false);
                  navigate("competitions");
                }}
              >
                Competitions
              </button>

              {user && (
                <button
                  type="button"
                  onClick={() => {
                    setMenuOpen(false);
                    navigate(
                      isAdministrator(user)
                        ? "admin-dashboard"
                        : isTeacher(user)
                          ? "teacher-dashboard"
                          : isGuardian(user)
                            ? "guardian-dashboard"
                            : "dashboard"
                    );
                  }}
                >
                  My Dashboard
                </button>
              )}

              {user && isStudent(user) && !studentDetails && (
                <button
                  type="button"
                  onClick={() => {
                    setMenuOpen(false);
                    navigate("student-profile");
                  }}
                >
                  Complete Profile
                </button>
              )}

              <div className="drawer-divider"></div>

              {!user ? (
                <>
                  <button
                    type="button"
                    onClick={() => {
                      setMenuOpen(false);
                      navigate("login");
                    }}
                  >
                    Log In
                  </button>
                  <button
                    type="button"
                    onClick={() => {
                      setMenuOpen(false);
                      navigate("register");
                    }}
                  >
                    Register
                  </button>
                </>
              ) : (
                <button
                  type="button"
                  onClick={() => {
                    setMenuOpen(false);
                    handleLogout();
                  }}
                >
                  Sign Out
                </button>
              )}

              <button
                type="button"
                onClick={() =>
                  setTheme((current) =>
                    current === "dark" ? "light" : "dark"
                  )
                }
              >
                Switch to {theme === "dark" ? "Light" : "Dark"} Mode
              </button>
            </nav>
          </aside>
        </div>
      )}

      <main>
        {message && (
          <div className="alert alert-success">{message}</div>
        )}

        {error && (
          <div className="alert alert-error">{error}</div>
        )}

        {/* FLUTTERWAVE PAYMENT RETURN */}

        {page === "payment-return" && (
          <PaymentReturn
            onBack={() => navigate("young-creators")}
          />
        )}

        {/* HOMEPAGE */}

        {page === "home" && (
          <>
            <section className="hero-section">
              <div className="hero-content">
                <span className="eyebrow">
                  LEARN | COMPETE | EXCEL
                </span>

                <h1>
                  Discover. Learn.
                  <span> Compete.</span>
                  <br />
                  Succeed.
                </h1>

                <p>
                  Welcome to BEARILLY Educational Competition — a
                  platform where students demonstrate knowledge,
                  develop skills and compete for opportunities to
                  excel.
                </p>

                <div className="hero-actions">
                  <button
                    className="button button-primary button-large"
                    onClick={() => navigate("register")}
                  >
                    Student Registration
                  </button>

                  <button
                    className="button button-light button-large"
                    onClick={() => navigate("login")}
                  >
                    Student Login
                  </button>
                </div>

                <div className="hero-note">
                  <span>*</span> Knowledge opens doors. Excellence
                  creates opportunities.
                </div>
              </div>

              <div className="hero-visual hero-mascot-visual">
                <div className="hero-decoration decoration-one"></div>
                <div className="hero-decoration decoration-two"></div>

                <BearMascot />

                <div className="floating-badge">
                  DISCOVER | LEARN | ACHIEVE
                </div>
              </div>
            </section>

            <section className="features-section">
              <div className="section-heading">
                <span className="eyebrow">
                  THE BEARILLY EXPERIENCE
                </span>

                <h2>More Than a Competition</h2>

                <p>
                  An educational journey designed to encourage
                  learning, participation and achievement.
                </p>
              </div>

              <div className="feature-grid">
                <article className="feature-card">
                  <div className="feature-icon">&#128218;</div>
                  <h3>Academic Excellence</h3>
                  <p>
                    Challenge yourself through structured educational
                    competitions and examinations.
                  </p>
                </article>

                <article className="feature-card">
                  <div className="feature-icon">&#127919;</div>
                  <h3>Skill Development</h3>
                  <p>
                    Build confidence, demonstrate creativity and
                    develop valuable skills.
                  </p>
                </article>

                <article className="feature-card">
                  <div className="feature-icon">&#127942;</div>
                  <h3>Recognition</h3>
                  <p>
                    Celebrate achievement through results, awards
                    and opportunities for recognition.
                  </p>
                </article>

                <article className="feature-card">
                  <div className="feature-icon">&#127912;</div>
                  <h3>Young Creators Studio</h3>
                  <p>
                    Explore creativity, showcase original ideas
                    and develop your talents through meaningful
                    projects.
                  </p>
                </article>

                <article className="feature-card">
                  <div className="feature-icon">&#129309;</div>
                  <h3>Collaboration &amp; Teamwork</h3>
                  <p>
                    Learn together, exchange ideas, work with others
                    and develop communication and teamwork skills.
                  </p>
                </article>

                <article className="feature-card">
                  <div className="feature-icon">&#128640;</div>
                  <h3>Innovation &amp; Discovery</h3>
                  <p>
                    Explore new ideas, solve problems, discover
                    opportunities and turn curiosity into meaningful
                    achievements.
                  </p>
                </article>
              </div>
            </section>

            <section className="cta-section">
              <div>
                <span className="eyebrow">TAKE THE NEXT STEP</span>
                <h2>Your Potential Deserves a Platform.</h2>
                <p>
                  Create your student account and begin your BEARILLY
                  journey.
                </p>
              </div>

              <button
                className="button button-gold button-large"
                onClick={() => navigate("register")}
              >
                Create Student Account
              </button>
            </section>
          </>
        )}

        {/* STUDENT REGISTRATION */}

        {page === "register" && (
          <section className="form-page">
            <div className="form-intro">
              <span className="eyebrow">BECOME A PARTICIPANT</span>
              <h1>Create Your Account</h1>
              <p>
                Register as a BEARILLY student to access competitions
                and educational opportunities.
              </p>
            </div>

            <form className="auth-form" onSubmit={handleRegister}>
              <div className="form-grid">
                <label>
                  First Name
                  <input
                    required
                    value={registerForm.first_name}
                    onChange={(event) =>
                      updateRegister("first_name", event.target.value)
                    }
                    placeholder="Enter first name"
                  />
                </label>

                <label>
                  Last Name
                  <input
                    required
                    value={registerForm.last_name}
                    onChange={(event) =>
                      updateRegister("last_name", event.target.value)
                    }
                    placeholder="Enter last name"
                  />
                </label>

                <label>
                  Username
                  <input
                    required
                    value={registerForm.username}
                    onChange={(event) =>
                      updateRegister("username", event.target.value)
                    }
                    placeholder="Choose a username"
                  />
                </label>

                <label>
                  Email Address
                  <input
                    type="email"
                    required
                    value={registerForm.email}
                    onChange={(event) =>
                      updateRegister("email", event.target.value)
                    }
                    placeholder="you@example.com"
                  />
                </label>

                <label>
                  Phone Number
                  <input
                    type="tel"
                    required
                    value={registerForm.phone_number}
                    onChange={(event) =>
                      updateRegister("phone_number", event.target.value)
                    }
                    placeholder="Enter phone number"
                  />
                </label>

                <div></div>

                <label>
                  Password
                  <input
                    type="password"
                    required
                    minLength="8"
                    value={registerForm.password}
                    onChange={(event) =>
                      updateRegister("password", event.target.value)
                    }
                    placeholder="Create a password"
                  />
                </label>

                <label>
                  Confirm Password
                  <input
                    type="password"
                    required
                    minLength="8"
                    value={registerForm.password_confirm}
                    onChange={(event) =>
                      updateRegister("password_confirm", event.target.value)
                    }
                    placeholder="Confirm your password"
                  />
                </label>
              </div>

              <button
                className="button button-primary button-large full-width"
                type="submit"
                disabled={loading}
              >
                {loading ? "Creating Account..." : "Create Student Account"}
              </button>

              <p className="form-switch">
                Already registered?{" "}
                <button
                  type="button"
                  onClick={() => navigate("login")}
                >
                  Log in
                </button>
              </p>
            </form>
          </section>
        )}

        {/* SHARED LOGIN */}

        {page === "login" && (
          <section className="form-page login-page">
            <div className="form-intro">
              <span className="eyebrow">WELCOME BACK</span>
              <h1>Account Login</h1>
              <p>
                Sign in with your BEARILLY account. Your role will
                determine which workspace you can access.
              </p>
            </div>

            <form
              className="auth-form compact-form"
              onSubmit={handleLogin}
            >
              <label>
                Username
                <input
                  required
                  value={loginForm.username}
                  onChange={(event) =>
                    updateLogin("username", event.target.value)
                  }
                  placeholder="Enter your username"
                />
              </label>

              <label>
                Password
                <input
                  type="password"
                  required
                  value={loginForm.password}
                  onChange={(event) =>
                    updateLogin("password", event.target.value)
                  }
                  placeholder="Enter your password"
                />
              </label>

              <p className="form-switch">
                <button
                  type="button"
                  onClick={() => navigate("forgot-password")}
                >
                  Forgot Password?
                </button>
              </p>

              <button
                className="button button-primary button-large full-width"
                type="submit"
                disabled={loading}
              >
                {loading ? "Signing In..." : "Sign In"}
              </button>

              <p className="form-switch">
                New to BEARILLY?{" "}
                <button
                  type="button"
                  onClick={() => navigate("register")}
                >
                  Create a student account
                </button>
              </p>
            </form>
          </section>
        )}

                {page === "email-verification" && (
          <section className="form-page login-page">
            <div className="form-intro">
              <span className="eyebrow">EMAIL VERIFICATION</span>
              <h1>Verify your email</h1>
              <p>
                A six-digit verification code has been sent to your
                registered email address. Enter the code below.
                The code expires after 10 minutes.
              </p>
            </div>

            <form
              className="auth-form compact-form"
              onSubmit={handleVerifyEmailOTP}
            >
              <label>
                Registered Email Address
                <input
                  type="email"
                  required
                  value={resendEmail}
                  onChange={(event) =>
                    setResendEmail(event.target.value)
                  }
                  placeholder="Enter your registered email"
                />
              </label>

              <label>
                Six-Digit Verification Code
                <input
                  type="text"
                  required
                  inputMode="numeric"
                  autoComplete="one-time-code"
                  maxLength={6}
                  pattern="[0-9]{6}"
                  value={verificationCode}
                  onChange={(event) =>
                    setVerificationCode(
                      event.target.value.replace(/\D/g, "").slice(0, 6)
                    )
                  }
                  placeholder="Enter 6-digit code"
                />
              </label>

              <button
                className="button button-primary button-large full-width"
                type="submit"
                disabled={verificationLoading}
              >
                {verificationLoading
                  ? "Verifying..."
                  : "Verify Email"}
              </button>
            </form>

            <form
              className="auth-form compact-form"
              onSubmit={handleResendVerification}
            >
              <button
                className="button button-outline button-large full-width"
                type="submit"
                disabled={resendLoading}
              >
                {resendLoading
                  ? "Sending New Code..."
                  : "Resend Verification Code"}
              </button>

              <p className="form-switch">
                Already verified?{" "}
                <button type="button" onClick={() => navigate("login")}>
                  Return to Sign In
                </button>
              </p>
            </form>
          </section>
        )}

        {/* STUDENT PROFILE CREATION */}

        {page === "student-profile" && isStudent(user) && (
          <section className="form-page">
            <div className="form-intro">
              <span className="eyebrow">STUDENT ONBOARDING</span>
              <h1>Complete Your Student Profile</h1>
              <p>
                Please provide your school and educational details
                to activate your BEARILLY student profile.
              </p>
            </div>

            <form
              className="auth-form"
              onSubmit={handleCreateStudentProfile}
            >
              <div className="form-grid">
                <label>
                  Date of Birth
                  <input
                    type="date"
                    value={profileForm.date_of_birth}
                    onChange={(event) =>
                      updateProfile("date_of_birth", event.target.value)
                    }
                  />
                </label>

                <label>
                  School Name
                  <input
                    required
                    maxLength="255"
                    value={profileForm.school_name}
                    onChange={(event) =>
                      updateProfile("school_name", event.target.value)
                    }
                    placeholder="Enter your school name"
                  />
                </label>

                <label className="full-width">
                  School Address
                  <textarea
                    rows="3"
                    value={profileForm.school_address}
                    onChange={(event) =>
                      updateProfile("school_address", event.target.value)
                    }
                    placeholder="Enter your school's address"
                  />
                </label>

                <label>
                  Current Class / Level
                  <input
                    required
                    maxLength="30"
                    value={profileForm.class_level}
                    onChange={(event) =>
                      updateProfile("class_level", event.target.value)
                    }
                    placeholder="Example: Primary 4 or JSS 2"
                  />
                </label>

                <label>
                  Competition Category
                  <select
                    required
                    value={profileForm.competition_category}
                    onChange={(event) =>
                      updateProfile(
                        "competition_category",
                        event.target.value
                      )
                    }
                  >
                    <option value="">Select your category</option>

                    {competitionCategories.map((category) => (
                      <option
                        key={category.value}
                        value={category.value}
                      >
                        {category.label}
                      </option>
                    ))}
                  </select>
                </label>

                <label>
                  State
                  <input
                    maxLength="100"
                    value={profileForm.state}
                    onChange={(event) =>
                      updateProfile("state", event.target.value)
                    }
                    placeholder="Enter state"
                  />
                </label>

                <label>
                  Country
                  <input
                    required
                    maxLength="100"
                    value={profileForm.country}
                    onChange={(event) =>
                      updateProfile("country", event.target.value)
                    }
                    placeholder="Enter country"
                  />
                </label>
              </div>

              <div className="profile-information">
                <strong>Important information</strong>
                <p>
                  Your BEARILLY registration number will be generated
                  automatically after your profile is successfully
                  created. Your profile will initially be marked
                  pending approval.
                </p>
              </div>

              <button
                className="button button-primary button-large full-width"
                type="submit"
                disabled={loading}
              >
                {loading ? "Saving Student Profile..." : "Save Student Profile"}
              </button>
            </form>
          </section>
        )}

        {/* ADMINISTRATOR DASHBOARD */}

        {page === "admin-dashboard" && isAdministrator(user) && (
          <section className="dashboard-page">
            <div className="dashboard-heading">
              <div>
                <span className="eyebrow">BEARILLY CONTROL CENTRE</span>
                <h1>Welcome, {accountName}!</h1>
                <p>
                  Manage platform operations, teachers, creators and
                  educational competition administration.
                </p>
              </div>

              <span className="status-pill">• Administrator Access</span>
            </div>

            <BearillyPurpose />

            <div className="dashboard-grid">
              <article className="dashboard-card">
                <div className="feature-icon">&#128214;</div>
                <h3>Examination Workspace</h3>
                <p>
                  Create and manage examinations, build the question
                  bank, configure answer options, and monitor student
                  examination attempts.
                </p>
                <button
                  className="text-button"
                  onClick={() => navigate("admin-examinations")}
                >
                  Open Examination Workspace →
                </button>
              </article>

              <article className="dashboard-card">
                <div className="feature-icon">&#128106;</div>
                <h3>Guardian Management</h3>
                <p>
                  Manage guardian accounts and authorized
                  guardian-student relationships.
                </p>
                <a
                  className="text-button"
                  href="http://127.0.0.1:8000/admin/students/guardianstudentlink/"
                  target="_blank"
                  rel="noreferrer"
                >
                  Open Guardian Link Administration &gt;
                </a>
              </article>

              <article className="dashboard-card">
                <div className="feature-icon">🎨</div>
                <h3>Young Creators Management</h3>
                <p>
                  Review student product submissions, approve or reject
                  creations, and publish approved products.
                </p>
                <button
                  className="text-button"
                  onClick={() => navigate("young-creators")}
                >
                  Open Product Management &gt;
                </button>
              </article>

              <article className="dashboard-card">
                <div className="feature-icon">&#127891;</div>
                <h3>Teacher Management</h3>
                <p>
                  Create teacher accounts, manage teacher information,
                  and configure teaching assignments.
                </p>
                <button
                  className="text-button"
                  onClick={() => navigate("teacher-management")}
                >
                  Open Teacher Management
                </button>
              </article>

              <article className="dashboard-card">
                <div className="feature-icon">&#127909;</div>
                <h3>Video Assessment &amp; Review</h3>
                <p>
                  Review student video submissions, monitor AI assessments,
                  and manage human judge evaluations.
                </p>
                <button
                  className="text-button"
                  onClick={() => navigate("admin-video-assessment")}
                >
                  Open Video Assessment
                </button>
              </article>

              <article className="dashboard-card">
                <div className="feature-icon">&#127942;</div>
                <h3>Competition &amp; Registration Management</h3>
                <p>
                  Create and manage competitions, configure registration
                  periods, manage competition categories, monitor student
                  registrations, and control competition availability.
                </p>

                <a
                  className="text-button"
                  href="http://127.0.0.1:8000/admin/competition/competition/"
                  target="_blank"
                  rel="noreferrer"
                >
                  Open Competition Management &gt;
                </a>

                <a
                  className="text-button"
                  href="http://127.0.0.1:8000/admin/competition/competitionregistration/"
                  target="_blank"
                  rel="noreferrer"
                >
                  Manage Student Registrations &gt;
                </a>
              </article>

              <article className="dashboard-card">
                <div className="feature-icon">&#127891;</div>
                <h3>Certificates &amp; Awards</h3>
                <p>
                  Review student certificate applications, approve awards,
                  generate certificate PDFs and manage certificate decisions.
                </p>
                <button
                  className="text-button"
                  onClick={() => navigate("certificates-admin")}
                >
                  Open Certificate Management &gt;
                </button>
              </article>
            </div>
          </section>
        )}

        {/* ADMIN TEACHER MANAGEMENT */}

        {page === "teacher-management" && isAdministrator(user) && (
          <section className="dashboard-page">
            <div className="dashboard-heading">
              <div>
                <span className="eyebrow">ADMINISTRATION</span>
                <h1>Teacher Management</h1>
                <p>
                  Create teacher accounts, manage teacher information
                  and configure teaching assignments.
                </p>
              </div>

              <button
                className="button button-outline"
                onClick={() => navigate("admin-dashboard")}
              >
                &lt; Back to Admin Dashboard
              </button>
            </div>

            <TeacherManagement />
          </section>
        )}

        {/* ADMIN VIDEO ASSESSMENT & REVIEW */}

        {page === "admin-video-assessment" &&
          isAdministrator(user) && (
            <AdminVideoAssessment
              onBack={() => navigate("admin-dashboard")}
            />
          )}

        {page === "certificates-admin" && isAdministrator(user) && (
          <AdminCertificates onBack={() => navigate("admin-dashboard")} />
        )}

        {/* TEACHER DASHBOARD */}

        {page === "teacher-dashboard" && isTeacher(user) && (
          <section className="dashboard-page">

            {/* TEACHER DASHBOARD NAVIGATION */}

            <nav
              className="teacher-dashboard-nav"
              aria-label="Teacher dashboard navigation"
            >
              <button
                type="button"
                className="teacher-nav-link active"
                onClick={() =>
                  window.scrollTo({ top: 0, behavior: "smooth" })
                }
              >
                <span aria-hidden="true">⌂</span>
                Dashboard
              </button>

              <button
                type="button"
                className="teacher-nav-link"
                onClick={() =>
                  document
                    .getElementById("teacher-account")
                    ?.scrollIntoView({
                      behavior: "smooth",
                      block: "start",
                    })
                }
              >
                <span aria-hidden="true">♙</span>
                My Account
              </button>

              <button
                type="button"
                className="teacher-nav-link"
                onClick={() =>
                  document
                    .getElementById("teacher-assignments")
                    ?.scrollIntoView({
                      behavior: "smooth",
                      block: "start",
                    })
                }
              >
                <span aria-hidden="true">▤</span>
                My Assignments
              </button>

              <button
                type="button"
                className="teacher-nav-link"
                onClick={() =>
                  document
                    .getElementById("teacher-question-bank")
                    ?.scrollIntoView({
                      behavior: "smooth",
                      block: "start",
                    })
                }
              >
                <span aria-hidden="true">✎</span>
                Question Bank
              </button>
            </nav>

            <div className="dashboard-heading">
              <div>
                <span className="eyebrow">TEACHER PORTAL</span>
                <h1>Welcome, {accountName}!</h1>
                <p>
                  View your teacher profile and assigned competition
                  and examination responsibilities.
                </p>
              </div>

              <span className="status-pill">• Teacher Account</span>
            </div>

            <BearillyPurpose />
            <ProfilePictureSettings user={user} onUpdated={setUser} />

            <div className="dashboard-grid" id="teacher-account">
              <article className="dashboard-card">
                <div className="feature-icon">👤</div>
                <h3>My Account</h3>
                <p>{user?.first_name} {user?.last_name}</p>
                <p>{user?.email}</p>
                <p>Role: TEACHER</p>
              </article>

              <article className="dashboard-card">
                <div className="feature-icon">🪪</div>
                <h3>Teacher Profile</h3>

                {teacherProfile ? (
                  <>
                    <p>
                      <strong>Employee Number:</strong>{" "}
                      {teacherProfile.employee_number}
                    </p>
                    <p>
                      <strong>Qualification:</strong>{" "}
                      {teacherProfile.qualification || "Not provided"}
                    </p>
                    <p>
                      <strong>Specialization:</strong>{" "}
                      {teacherProfile.specialization || "Not provided"}
                    </p>
                    <p>
                      <strong>School:</strong>{" "}
                      {teacherProfile.school_name || "Not provided"}
                    </p>
                    <span className="coming-soon">
                      {teacherProfile.is_active
                        ? "Teacher Profile Active"
                        : "Teacher Profile Inactive"}
                    </span>
                  </>
                ) : (
                  <p>Teacher profile information is not available.</p>
                )}
              </article>

              <article
                className="dashboard-card"
                id="teacher-assignments"
              >
                <div className="feature-icon">🏆
</div>
                <h3>My Competition Assignments</h3>
                <p>
                  {teacherCompetitionAssignments.length} assignment(s)
                  recorded.
                </p>

                {teacherCompetitionAssignments.length > 0 ? (
                  teacherCompetitionAssignments.map((assignment) => (
                    <p key={assignment.id}>
                      <strong>
                        {assignment.competition_name || "Competition"}
                      </strong>
                      {" — "}
                      {assignment.category_name || assignment.category}
                    </p>
                  ))
                ) : (
                  <p>No competition assignments have been made yet.</p>
                )}
              </article>

              <article className="dashboard-card">
                <div className="feature-icon">📝</div>
                <h3>My Examination Assignments</h3>
                <p>
                  {teacherExaminationAssignments.length} assignment(s)
                  recorded.
                </p>

                {teacherExaminationAssignments.length > 0 ? (
                  teacherExaminationAssignments.map((assignment) => (
                    <p key={assignment.id}>
                      <strong>
                        {assignment.examination_title || "Examination"}
                      </strong>
                    </p>
                  ))
                ) : (
                  <p>No examination assignments have been made yet.</p>
                )}
              </article>

              <article className="dashboard-card">
                <div className="feature-icon">📚</div>
                <h3>Competitions</h3>
                <p>
                  View competitions available on the BEARILLY platform.
                </p>
                <button
                  className="text-button"
                  onClick={() => navigate("competitions")}
                >
                  View Competitions &gt;
                </button>
              </article>

              <article className="dashboard-card">
                <div className="feature-icon">🎨</div>
                <h3>Young Creators Marketplace</h3>
                <p>
                  Explore published products created by BEARILLY students.
                </p>
                <button
                  className="text-button"
                  onClick={() => navigate("young-creators")}
                >
                  Explore Marketplace →
                </button>
              </article>
            </div>

            <div id="teacher-question-bank">
              <TeacherQuestionWorkspace
                examinationAssignments={teacherExaminationAssignments}
              />
            </div>

            <div className="portal-page-actions">
              <button
                className="button button-outline"
                onClick={() =>
                  loadTeacherWorkspace().catch((err) => setError(err.message))
                }
                disabled={loading}
              >
                Refresh My Assignments
              </button>
            </div>
          </section>
        )}

        {/* ADMIN EXAMINATION WORKSPACE */}

        {page === "admin-examinations" && isAdministrator(user) && (
          <AdminExaminations
            onBack={() => navigate("admin-dashboard")}
          />
        )}

        {/* GUARDIAN DASHBOARD */}

        {page === "guardian-dashboard" && isGuardian(user) && (
          <>
            <ProfilePictureSettings user={user} onUpdated={setUser} />
            <GuardianPortal
              user={user}
              onBack={() => navigate("home")}
            />
          </>
        )}

        {/* YOUNG CREATORS STUDIO */}

        {page === "young-creators" && (
          <YoungCreatorsStudio
            user={user}
            onBack={() =>
              navigate(
                isAdministrator(user)
                  ? "admin-dashboard"
                  : isTeacher(user)
                    ? "teacher-dashboard"
                    : isGuardian(user)
                      ? "guardian-dashboard"
                      : user
                        ? "dashboard"
                        : "home"
              )
            }
          />
        )}

        {/* STUDENT DASHBOARD */}

        {page === "dashboard" && isStudent(user) && (
          <StudentDashboard
            user={user}
            studentDetails={studentDetails}
            registrations={registrations}
            competitionCategories={competitionCategories}
            onNavigate={(destination) => {
              const routes = {
                exams: "examinations",
                videos: "video-submissions",
                creators: "young-creators",
              };

              navigate(routes[destination] || destination);
            }}
            onUserUpdate={(updatedProfile) => {
              if (updatedProfile) {
                setUser(updatedProfile);
              }
            }}
          />
        )}

        {/* STUDENT EXAMINATION WORKSPACE */}

        {page === "examinations" && isStudent(user) && (
          <Examinations
            onBack={() => navigate("dashboard")}
          />
        )}

        {/* VIDEO SUBMISSION WORKSPACE */}

        {page === "video-submissions" && isStudent(user) && (
          <VideoSubmissions
            onBack={() => navigate("dashboard")}
          />
        )}

        {/* PRIZE CENTRE WORKSPACE */}

        {page === "prize-centre" && isStudent(user) && (
          <PrizeCentre
            onBack={() => navigate("dashboard")}
          />
        )}

        {/* COMPETITIONS LIST */}

        {page === "competitions" && (
          <section className="dashboard-page">
            <div className="dashboard-heading">
              <div>
                <span className="eyebrow">DISCOVER OPPORTUNITIES</span>
                <h1>Competitions</h1>
                <p>
                  Explore educational competitions available on BEARILLY.
                </p>
              </div>

              <button
                className="button button-outline"
                onClick={loadCompetitions}
                disabled={loading}
              >
                {loading ? "Refreshing..." : "Refresh"}
              </button>
            </div>

            {loading && (
              <p className="loading-text">Loading competitions...</p>
            )}

            {!loading && competitions.length === 0 && (
              <div className="empty-state">
                <div className="feature-icon">📚</div>
                <h2>No competitions to display yet</h2>
                <p>
                  Published competitions will appear here when they
                  become available.
                </p>
              </div>
            )}

            <div className="competition-grid">
              {competitions.map((competition) => (
                <article
                  className="competition-card"
                  key={competition.id}
                >
                  <span className="status-pill">
                    {competition.status_display || competition.status}
                  </span>

                  <h2>
                    <button
                      type="button"
                      className="text-button"
                      onClick={() => openCompetition(competition)}
                    >
                      {competition.name}
                    </button>
                  </h2>

                  <p>{competition.description}</p>

                  <p>
                    <strong>Starts:</strong>{" "}
                    {formatDateTime(competition.start_date)}
                  </p>

                  <p>
                    <strong>Ends:</strong>{" "}
                    {formatDateTime(competition.end_date)}
                  </p>

                  <button
                    type="button"
                    className="button button-outline"
                    onClick={() => openCompetition(competition)}
                  >
                    View Competition Details &gt;
                  </button>

                  {competition.categories?.length > 0 && (
                    <div className="category-list">
                      {competition.categories.map((category) => (
                        <span key={category.id}>
                          {category.level_display || category.level}
                        </span>
                      ))}
                    </div>
                  )}
                </article>
              ))}
            </div>
          </section>
        )}

        {/* COMPETITION DETAILS AND REGISTRATION */}

        {page === "competition-details" && selectedCompetition && (
          <section className="dashboard-page">
            <button
              type="button"
              className="button button-outline"
              onClick={returnToCompetitions}
            >
              &lt; Back to Competitions
            </button>

            <div className="form-page">
              <div className="form-intro">
                <span className="eyebrow">BEARILLY COMPETITION</span>
                <h1>{selectedCompetition.name}</h1>

                <span className="status-pill">
                  {selectedCompetition.status_display ||
                    selectedCompetition.status}
                </span>

                <p>
                  {selectedCompetition.description ||
                    "Competition information will be announced."}
                </p>
              </div>

              <article className="competition-card">
                <h2>Competition Information</h2>

                <p>
                  <strong>Competition:</strong>{" "}
                  {selectedCompetition.name}
                </p>

                <p>
                  <strong>Status:</strong>{" "}
                  {selectedCompetition.status_display ||
                    selectedCompetition.status ||
                    "Not specified"}
                </p>

                <p>
                  <strong>Registration Opens:</strong>{" "}
                  {formatDateTime(selectedCompetition.registration_start)}
                </p>

                <p>
                  <strong>Registration Closes:</strong>{" "}
                  {formatDateTime(selectedCompetition.registration_end)}
                </p>

                <p>
                  <strong>Competition Starts:</strong>{" "}
                  {formatDateTime(selectedCompetition.start_date)}
                </p>

                <p>
                  <strong>Competition Ends:</strong>{" "}
                  {formatDateTime(selectedCompetition.end_date)}
                </p>

                <h2>Eligible Categories</h2>

                {availableCompetitionCategories.length > 0 ? (
                  <div className="category-list">
                    {availableCompetitionCategories.map((category) => (
                      <span key={category.id}>
                        {category.level_display || category.level}
                      </span>
                    ))}
                  </div>
                ) : (
                  <p>
                    No active categories have been configured for this
                    competition yet.
                  </p>
                )}

                <div className="profile-information">
                  <strong>Student participation</strong>
                  <p>
                    Select an eligible category below to submit your
                    competition registration.
                  </p>
                </div>

                {currentRegistration ? (
                  <div className="profile-information">
                    <strong>Registration recorded</strong>
                    <p>
                      You have already registered for this competition.
                    </p>
                    <p>
                      <strong>Registration ID:</strong>{" "}
                      {currentRegistration.id}
                    </p>
                    <p>
                      <strong>Category:</strong>{" "}
                      {currentRegistration.category_name ||
                        "Selected category"}
                    </p>
                    <p>
                      <strong>Status:</strong>{" "}
                      {currentRegistration.status_display ||
                        currentRegistration.status}
                    </p>
                  </div>
                ) : !user ? (
                  <div className="profile-information">
                    <strong>Login required</strong>
                    <p>
                      Please log in or create a student account before
                      registering. You will return to this competition
                      after logging in.
                    </p>

                    <button
                      type="button"
                      className="button button-primary button-large full-width"
                      onClick={() => {
                        clearMessages();
                        setPage("login");
                      }}
                    >
                      Log In to Register
                    </button>

                    <p className="form-switch">
                      New to BEARILLY?{" "}
                      <button
                        type="button"
                        onClick={() => {
                          clearMessages();
                          setPage("register");
                        }}
                      >
                        Create an account
                      </button>
                    </p>
                  </div>
                ) : !isStudent(user) ? (
                  <div className="profile-information">
                    <strong>Student account required</strong>
                    <p>
                      Competition registration is available to student
                      accounts. You are currently signed in with a{" "}
                      {isGuardian(user)
                        ? "guardian"
                        : isTeacher(user)
                          ? "teacher"
                          : "administrator"}{" "}
                      account.
                    </p>
                  </div>
                ) : !studentDetails ? (
                  <div className="profile-information">
                    <strong>Student profile required</strong>
                    <p>
                      Complete your student profile before registering
                      for this competition.
                    </p>
                    <button
                      type="button"
                      className="button button-primary button-large full-width"
                      onClick={() => navigate("student-profile")}
                    >
                      Complete Student Profile
                    </button>
                  </div>
                ) : selectedCompetition.status !== "REGISTRATION_OPEN" ? (
                  <div className="profile-information">
                    <strong>Registration unavailable</strong>
                    <p>
                      Registration is not currently open for this
                      competition.
                    </p>
                  </div>
                ) : availableCompetitionCategories.length === 0 ? (
                  <div className="profile-information">
                    <strong>Categories unavailable</strong>
                    <p>
                      Please check again when competition categories
                      have been configured.
                    </p>
                  </div>
                ) : (
                  <form
                    className="auth-form"
                    onSubmit={handleCompetitionRegistration}
                  >
                    <h2>Register for this Competition</h2>

                    <label>
                      Select Competition Category

                      <select
                        required
                        value={selectedCategoryId}
                        onChange={(event) =>
                          setSelectedCategoryId(event.target.value)
                        }
                      >
                        <option value="">
                          Choose an eligible category
                        </option>

                        {availableCompetitionCategories.map((category) => (
                          <option
                            key={category.id}
                            value={category.id}
                          >
                            {category.level_display || category.level}
                          </option>
                        ))}
                      </select>
                    </label>

                    <button
                      type="submit"
                      className="button button-primary button-large full-width"
                      disabled={
                        registrationLoading || !selectedCategoryId
                      }
                    >
                      {registrationLoading
                        ? "Submitting Registration..."
                        : "Register for Competition"}
                    </button>
                  </form>
                )}

                <button
                  type="button"
                  className="button button-outline full-width"
                  onClick={returnToCompetitions}
                >
                  Return to Competitions
                </button>
              </article>
            </div>
          </section>
        )}

        {page === "competition-details" && !selectedCompetition && (
          <section className="dashboard-page">
            <div className="empty-state">
              <h2>Competition not selected</h2>
              <p>
                Please return to the competitions list and select
                a competition.
              </p>
              <button
                className="button button-primary"
                onClick={returnToCompetitions}
              >
                View Competitions
              </button>
            </div>
          </section>
        )}
      </main>

      <footer className="site-footer">
        <div className="footer-brand">
          <span className="brand-mark" aria-hidden="true">B</span>
          <strong>BEARILLY</strong>
        </div>
        <nav className="footer-socials" aria-label="Social media">
  <a href="#" aria-label="LinkedIn">in</a>
  <a href="#" aria-label="X">X</a>
  <a href="#" aria-label="Instagram">◎</a>
  <a href="#" aria-label="Facebook">f</a>
</nav>
<small>© {new Date().getFullYear()} BEARILLY Educational Competition</small>
      </footer>

        {page === "home" && (
        <div
          style={{
            textAlign: "center",
            padding: "12px 16px 18px",
            color: "#849187",
            fontSize: "11px",
          }}
        >
          Powered by{" "}
          <strong style={{ color: "#23845D", fontWeight: 600 }}>
          ALPHA DIGITAL
          </strong>
        </div>
      )}
    </div>
  );
}

export default App;
