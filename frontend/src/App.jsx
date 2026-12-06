import { useEffect, useState } from "react";
import {
  confirmPasswordReset,
  getAccountProfile,
  getAccessToken,
  loginStudent,
  logout,
  registerStudent,
  requestPasswordReset,
} from "./api.js";
import AdminDashboard from "./AdminDashboard.jsx";
import Examinations from "./Examinations.jsx";
import PublicHome from "./PublicHome.jsx";
import StudentDashboard from "./StudentDashboard.jsx";
import VideoSubmissions from "./VideoSubmissions.jsx";
import YoungCreatorsStudio from "./YoungCreatorsStudio.jsx";
import "./App.css";
import "./Portal.css";

const STUDENT_CLASSES = [
  "Primary 3",
  "Primary 4",
  "Primary 5",
  "Primary 6",
  "JSS 1",
  "JSS 2",
  "JSS 3",
  "SS1",
  "SS2",
  "SS3",
];

const ACADEMIC_CATEGORIES = [
  "Primary",
  "Junior Secondary",
  "Senior Secondary",
];

const CURRENT_YEAR = new Date().getFullYear();

function getInitialPage() {
  return window.location.pathname.replace(/\/+$/, "") === "/reset-password"
    ? "reset-password"
    : "home";
}

function hasAdminAccess(account) {
  return account?.role === "admin" && account?.is_staff === true;
}

const EMPTY_REGISTER_FORM = {
  username: "",
  email: "",
  first_name: "",
  last_name: "",
  date_of_birth: "",
  school_name: "",
  student_class: "",
  academic_category: "",
  favorite_subject: "",
  parent_name: "",
  parent_phone: "",
  parent_email: "",
  parent_consent: false,
  password: "",
  password_confirm: "",
};

function App() {
  const [page, setPage] = useState(getInitialPage);
  const [resetLink, setResetLink] = useState(() => {
    const query = new URLSearchParams(window.location.search);
    return { uid: query.get("uid") || "", token: query.get("token") || "" };
  });
  const [sessionReady, setSessionReady] = useState(() => !getAccessToken());
  const [user, setUser] = useState(null);
  const [loginForm, setLoginForm] = useState({ username: "", password: "" });
  const [registerForm, setRegisterForm] = useState(EMPTY_REGISTER_FORM);
  const [recoveryEmail, setRecoveryEmail] = useState("");
  const [resetForm, setResetForm] = useState({
    new_password: "",
    new_password_confirm: "",
  });
  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    if (!getAccessToken()) {
      return undefined;
    }

    let active = true;
    getAccountProfile()
      .then((account) => {
        if (!active) return;
        if (account.role === "student" || hasAdminAccess(account)) {
          setUser(account);
          setPage(account.role === "student" ? "dashboard" : "admin");
        } else {
          logout();
          setError("This account does not have access to the competition portal.");
        }
      })
      .catch((sessionError) => {
        if (!active) return;
        logout();
        setError(sessionError.message || "Please sign in again.");
      })
      .finally(() => {
        if (active) setSessionReady(true);
      });

    return () => {
      active = false;
    };
  }, []);

  function navigate(nextPage) {
    setPage(nextPage);
    setError("");
    setMessage("");
    if (
      nextPage !== "reset-password" &&
      window.location.pathname.replace(/\/+$/, "") === "/reset-password"
    ) {
      window.history.replaceState({}, "", "/");
    }
    window.scrollTo({ top: 0, behavior: "smooth" });
  }

  async function refreshCurrentUser() {
    try {
      const account = await getAccountProfile();
      setUser(account);
      return account;
    } catch (refreshError) {
      setError(refreshError.message || "Unable to refresh your account.");
      return null;
    }
  }

  async function handleLogin(event) {
    event.preventDefault();
    setLoading(true);
    setError("");
    setMessage("");
    try {
      const response = await loginStudent(
        loginForm.username.trim(),
        loginForm.password
      );
      const account = response.user;
      if (account?.role === "student" || hasAdminAccess(account)) {
        setUser(account);
        navigate(account.role === "student" ? "dashboard" : "admin");
      } else {
        logout();
        setError(
          "This account is not a student or an enabled competition administrator."
        );
      }
    } catch (loginError) {
      setError(loginError.message || "Unable to sign in.");
    } finally {
      setLoading(false);
    }
  }

  async function handleRegister(event) {
    event.preventDefault();
    setLoading(true);
    setError("");
    setMessage("");
    try {
      await registerStudent(registerForm);
      setLoginForm({ username: registerForm.username, password: "" });
      setRegisterForm(EMPTY_REGISTER_FORM);
      setMessage("Your account is ready. Sign in to open your dashboard.");
      setPage("login");
      window.scrollTo({ top: 0, behavior: "smooth" });
    } catch (registrationError) {
      setError(registrationError.message || "Unable to create your account.");
    } finally {
      setLoading(false);
    }
  }

  async function handlePasswordRecovery(event) {
    event.preventDefault();
    setLoading(true);
    setError("");
    setMessage("");
    try {
      const response = await requestPasswordReset(recoveryEmail.trim());
      setMessage(response.detail);
    } catch (recoveryError) {
      setError(recoveryError.message || "Unable to request a password reset.");
    } finally {
      setLoading(false);
    }
  }

  async function handlePasswordReset(event) {
    event.preventDefault();
    setLoading(true);
    setError("");
    setMessage("");
    try {
      const response = await confirmPasswordReset({
        ...resetLink,
        ...resetForm,
      });
      window.history.replaceState({}, "", "/");
      setResetLink({ uid: "", token: "" });
      setResetForm({ new_password: "", new_password_confirm: "" });
      setMessage(response.detail);
      setPage("login");
      window.scrollTo({ top: 0, behavior: "smooth" });
    } catch (resetError) {
      setError(resetError.message || "Unable to reset your password.");
    } finally {
      setLoading(false);
    }
  }

  function handleLogout() {
    logout();
    setUser(null);
    setLoginForm({ username: "", password: "" });
    navigate("home");
  }

  function renderAuthPage() {
    if (page === "login") {
      return (
        <section className="form-page login-page">
          <div className="form-intro">
            <span className="eyebrow">WELCOME BACK</span>
            <h1>Student login</h1>
            <p>Sign in to see your competition progress and results.</p>
          </div>
          <form className="auth-form compact-form" onSubmit={handleLogin}>
            <label>
              Username
              <input
                autoComplete="username"
                required
                value={loginForm.username}
                onChange={(event) =>
                  setLoginForm({ ...loginForm, username: event.target.value })
                }
              />
            </label>
            <label>
              Password
              <input
                type="password"
                autoComplete="current-password"
                required
                value={loginForm.password}
                onChange={(event) =>
                  setLoginForm({ ...loginForm, password: event.target.value })
                }
              />
            </label>
            <button
              className="button button-primary button-large full-width"
              disabled={loading}
            >
              {loading ? "Signing in…" : "Sign in"}
            </button>
            <p className="form-switch">
              <button type="button" onClick={() => navigate("recover")}>
                Forgot your password?
              </button>
            </p>
            <p className="form-switch">
              New to BEARILLY?{" "}
              <button type="button" onClick={() => navigate("register")}>
                Create an account
              </button>
            </p>
          </form>
        </section>
      );
    }

    if (page === "register") {
      return (
        <section className="form-page">
          <div className="form-intro">
            <span className="eyebrow">JOIN THE COMPETITION</span>
            <h1>Create your student account</h1>
            <p>
              Please ask a parent or guardian to help with the required details
              and consent.
            </p>
          </div>
          <form className="auth-form" onSubmit={handleRegister}>
            <div className="form-grid">
              <label>
                Username
                <input
                  autoComplete="username"
                  required
                  value={registerForm.username}
                  onChange={(event) =>
                    setRegisterForm({
                      ...registerForm,
                      username: event.target.value,
                    })
                  }
                />
              </label>
              <label>
                Email address
                <input
                  type="email"
                  autoComplete="email"
                  required
                  value={registerForm.email}
                  onChange={(event) =>
                    setRegisterForm({
                      ...registerForm,
                      email: event.target.value,
                    })
                  }
                />
              </label>
              <label>
                First name
                <input
                  autoComplete="given-name"
                  required
                  value={registerForm.first_name}
                  onChange={(event) =>
                    setRegisterForm({
                      ...registerForm,
                      first_name: event.target.value,
                    })
                  }
                />
              </label>
              <label>
                Last name
                <input
                  autoComplete="family-name"
                  required
                  value={registerForm.last_name}
                  onChange={(event) =>
                    setRegisterForm({
                      ...registerForm,
                      last_name: event.target.value,
                    })
                  }
                />
              </label>
              <label>
                Date of birth
                <input
                  type="date"
                  required
                  value={registerForm.date_of_birth}
                  onChange={(event) =>
                    setRegisterForm({
                      ...registerForm,
                      date_of_birth: event.target.value,
                    })
                  }
                />
              </label>
              <label>
                School name
                <input
                  required
                  autoComplete="organization"
                  value={registerForm.school_name}
                  onChange={(event) =>
                    setRegisterForm({
                      ...registerForm,
                      school_name: event.target.value,
                    })
                  }
                />
              </label>
              <label>
                Current class
                <select
                  required
                  value={registerForm.student_class}
                  onChange={(event) => {
                    const studentClass = event.target.value;
                    const academicCategory = studentClass.startsWith("Primary")
                      ? "Primary"
                      : studentClass.startsWith("JSS")
                        ? "Junior Secondary"
                        : "Senior Secondary";
                    setRegisterForm({
                      ...registerForm,
                      student_class: studentClass,
                      academic_category: studentClass
                        ? academicCategory
                        : "",
                    });
                  }}
                >
                  <option value="">Choose your class</option>
                  {STUDENT_CLASSES.map((studentClass) => (
                    <option key={studentClass}>{studentClass}</option>
                  ))}
                </select>
              </label>
              <label>
                Academic category
                <select
                  aria-describedby="academic-category-hint"
                  aria-label="Academic category"
                  required
                  value={registerForm.academic_category}
                  onChange={(event) =>
                    setRegisterForm({
                      ...registerForm,
                      academic_category: event.target.value,
                    })
                  }
                >
                  <option value="">Choose a category</option>
                  {ACADEMIC_CATEGORIES.map((category) => (
                    <option key={category}>{category}</option>
                  ))}
                </select>
                <small id="academic-category-hint">
                  Choose the category that matches your current class.
                </small>
              </label>
              <label>
                Favourite examination subject
                <input
                  required
                  value={registerForm.favorite_subject}
                  onChange={(event) =>
                    setRegisterForm({
                      ...registerForm,
                      favorite_subject: event.target.value,
                    })
                  }
                />
              </label>
              <label>
                Parent or guardian name
                <input
                  required
                  value={registerForm.parent_name}
                  onChange={(event) =>
                    setRegisterForm({
                      ...registerForm,
                      parent_name: event.target.value,
                    })
                  }
                />
              </label>
              <label>
                Parent or guardian phone
                <input
                  type="tel"
                  required
                  autoComplete="tel"
                  value={registerForm.parent_phone}
                  onChange={(event) =>
                    setRegisterForm({
                      ...registerForm,
                      parent_phone: event.target.value,
                    })
                  }
                />
              </label>
              <label>
                Parent or guardian email (optional)
                <input
                  type="email"
                  value={registerForm.parent_email}
                  onChange={(event) =>
                    setRegisterForm({
                      ...registerForm,
                      parent_email: event.target.value,
                    })
                  }
                />
              </label>
              <label>
                Create password
                <input
                  type="password"
                  autoComplete="new-password"
                  minLength="8"
                  required
                  value={registerForm.password}
                  onChange={(event) =>
                    setRegisterForm({
                      ...registerForm,
                      password: event.target.value,
                    })
                  }
                />
              </label>
              <label>
                Confirm password
                <input
                  type="password"
                  autoComplete="new-password"
                  minLength="8"
                  required
                  value={registerForm.password_confirm}
                  onChange={(event) =>
                    setRegisterForm({
                      ...registerForm,
                      password_confirm: event.target.value,
                    })
                  }
                />
              </label>
            </div>
            <label className="consent-field">
              <input
                type="checkbox"
                required
                checked={registerForm.parent_consent}
                onChange={(event) =>
                  setRegisterForm({
                    ...registerForm,
                    parent_consent: event.target.checked,
                  })
                }
              />
              <span>
                My parent or guardian gives consent for me to create an account
                and take part in the competition. They understand that, if AI
                evaluation is enabled, only my written pitch summary may be
                sent to Google Gemini; my video and profile details are not
                sent.
              </span>
            </label>
            <button
              className="button button-primary button-large full-width"
              disabled={loading}
            >
              {loading ? "Creating account…" : "Create student account"}
            </button>
            <p className="form-switch">
              Already registered?{" "}
              <button type="button" onClick={() => navigate("login")}>
                Sign in
              </button>
            </p>
          </form>
        </section>
      );
    }

    if (page === "recover") {
      return (
        <section className="form-page login-page">
          <div className="form-intro">
            <span className="eyebrow">ACCOUNT RECOVERY</span>
            <h1>Reset your password</h1>
            <p>
              Enter the email on your account. If it is registered, we’ll send
              password reset instructions.
            </p>
          </div>
          <form
            className="auth-form compact-form"
            onSubmit={handlePasswordRecovery}
          >
            <label>
              Account email
              <input
                type="email"
                autoComplete="email"
                required
                value={recoveryEmail}
                onChange={(event) => setRecoveryEmail(event.target.value)}
              />
            </label>
            <button
              className="button button-primary button-large full-width"
              disabled={loading}
            >
              {loading ? "Sending…" : "Send reset instructions"}
            </button>
            <p className="form-switch">
              <button type="button" onClick={() => navigate("login")}>
                Back to login
              </button>
            </p>
          </form>
        </section>
      );
    }

    if (page === "reset-password") {
      return (
        <section className="form-page login-page">
          <div className="form-intro">
            <span className="eyebrow">ACCOUNT RECOVERY</span>
            <h1>Choose a new password</h1>
            <p>This reset link can only be used once and may expire.</p>
          </div>
          {resetLink.uid && resetLink.token ? (
            <form
              className="auth-form compact-form"
              onSubmit={handlePasswordReset}
            >
              <label>
                New password
                <input
                  type="password"
                  autoComplete="new-password"
                  minLength="8"
                  required
                  value={resetForm.new_password}
                  onChange={(event) =>
                    setResetForm({
                      ...resetForm,
                      new_password: event.target.value,
                    })
                  }
                />
              </label>
              <label>
                Confirm new password
                <input
                  type="password"
                  autoComplete="new-password"
                  minLength="8"
                  required
                  value={resetForm.new_password_confirm}
                  onChange={(event) =>
                    setResetForm({
                      ...resetForm,
                      new_password_confirm: event.target.value,
                    })
                  }
                />
              </label>
              <button
                className="button button-primary button-large full-width"
                disabled={loading}
              >
                {loading ? "Updating…" : "Save new password"}
              </button>
            </form>
          ) : (
            <div className="auth-form compact-form">
              <p className="portal-muted">
                This reset link is incomplete. Request a new one to continue.
              </p>
              <button
                type="button"
                className="button button-primary"
                onClick={() => navigate("recover")}
              >
                Request another link
              </button>
            </div>
          )}
        </section>
      );
    }

    return null;
  }

  if (!sessionReady) {
    return (
      <div className="bearilly-app">
        <div className="portal-loading session-loading">Loading your session…</div>
      </div>
    );
  }

  return (
    <div className="bearilly-app">
      <header className="site-header">
        <a
          className="brand"
          href="/"
          onClick={(event) => {
            event.preventDefault();
            navigate("home");
          }}
        >
          <span className="brand-mark">B</span>
          <span>
            <strong>BEARILLY</strong>
            <small>EDUCATIONAL COMPETITION</small>
          </span>
        </a>

        <nav className="main-nav" aria-label="Main navigation">
          <button type="button" onClick={() => navigate("home")}>
            Home
          </button>
          {!user && (
            <button
              type="button"
              onClick={() => {
                navigate("home");
                window.setTimeout(
                  () =>
                    document
                      .getElementById("stages")
                      ?.scrollIntoView({ behavior: "smooth" }),
                  0
                );
              }}
            >
              Stages
            </button>
          )}
          <button type="button" onClick={() => navigate("creators")}>
            Product catalogue
          </button>
          {user && (
            <button
              type="button"
              onClick={() =>
                navigate(user.role === "student" ? "dashboard" : "admin")
              }
            >
              Dashboard
            </button>
          )}
        </nav>

        <div className="header-actions">
          {user ? (
            <button
              type="button"
              className="button button-outline"
              onClick={handleLogout}
            >
              Sign out
            </button>
          ) : (
            <>
              <button
                type="button"
                className="button button-outline"
                onClick={() => navigate("login")}
              >
                Log in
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
      </header>

      <main>
        {message && <div className="alert alert-success">{message}</div>}
        {error && <div className="alert alert-error">{error}</div>}

        {page === "home" && <PublicHome onNavigate={navigate} />}
        {["login", "register", "recover", "reset-password"].includes(page) &&
          renderAuthPage()}
        {page === "dashboard" && user?.role === "student" && (
          <StudentDashboard
            user={user}
            onNavigate={navigate}
            onUserUpdate={refreshCurrentUser}
          />
        )}
        {page === "admin" && hasAdminAccess(user) && (
          <AdminDashboard user={user} onUserUpdate={refreshCurrentUser} />
        )}
        {page === "exams" && user?.role === "student" && (
          <Examinations
            onBack={() => navigate("dashboard")}
            onStageAdvanced={() => void refreshCurrentUser()}
          />
        )}
        {page === "videos" && user?.role === "student" && (
          <VideoSubmissions
            currentStage={user.current_stage}
            onBack={() => navigate("dashboard")}
          />
        )}
        {page === "creators" && (
          <YoungCreatorsStudio
            user={user}
            currentStage={user?.current_stage}
            onBack={user ? () => navigate("dashboard") : undefined}
            onNavigate={navigate}
          />
        )}
      </main>

      <footer className="site-footer">
        <div className="footer-brand">
          <span className="brand-mark">B</span>
          <strong>BEARILLY</strong>
        </div>
        <p>Empowering students through knowledge, creativity, and excellence.</p>
        <small>
          © {CURRENT_YEAR} BEARILLY Educational Competition. All rights
          reserved.
        </small>
      </footer>
    </div>
  );
}

export default App;
