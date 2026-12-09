
import { useState } from "react";
import {
  requestPasswordReset,
  confirmPasswordReset,
} from "./api/client";

export default function PasswordRecovery({ mode = "request", onBack }) {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [passwordConfirm, setPasswordConfirm] = useState("");
  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  const params = new URLSearchParams(window.location.search);
  const uid = params.get("uid");
  const token = params.get("token");

  const isResetMode = mode === "reset";

  async function handleRequest(event) {
    event.preventDefault();
    setMessage("");
    setError("");

    if (!email.trim()) {
      setError("Please enter your registered email address.");
      return;
    }

    setLoading(true);

    try {
      const response = await requestPasswordReset(email.trim());
      setMessage(
        response?.message ||
          "If an account exists for that email address, password-reset instructions have been sent."
      );
    } catch (err) {
      setError(err.message || "Unable to process your request.");
    } finally {
      setLoading(false);
    }
  }

  async function handleReset(event) {
    event.preventDefault();
    setMessage("");
    setError("");

    if (!uid || !token) {
      setError("This password-reset link is invalid or incomplete.");
      return;
    }

    if (password.length < 8) {
      setError("Your new password must contain at least 8 characters.");
      return;
    }

    if (password !== passwordConfirm) {
      setError("Your passwords do not match.");
      return;
    }

    setLoading(true);

    try {
      const response = await confirmPasswordReset({
        uid,
        token,
        password,
        password_confirm: passwordConfirm,
      });

      setMessage(
        response?.message ||
          "Your password has been reset successfully. You can now sign in."
      );
      setPassword("");
      setPasswordConfirm("");
    } catch (err) {
      setError(err.message || "Password reset failed. The link may have expired.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="form-page">
      <section className="form-intro">
        <h1>{isResetMode ? "Create a New Password" : "Forgot Password?"}</h1>
        <p>
          {isResetMode
            ? "Enter and confirm your new BEARILLY account password."
            : "Enter your registered email address to receive password-reset instructions."}
        </p>
      </section>

      <form
        className="auth-form compact-form"
        onSubmit={isResetMode ? handleReset : handleRequest}
      >
        {!isResetMode ? (
          <label>
            Email Address
            <input
              type="email"
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              placeholder="Enter your registered email"
              required
            />
          </label>
        ) : (
          <>
            <label>
              New Password
              <input
                type="password"
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                placeholder="Enter your new password"
                autoComplete="new-password"
                required
              />
            </label>

            <label>
              Confirm New Password
              <input
                type="password"
                value={passwordConfirm}
                onChange={(event) => setPasswordConfirm(event.target.value)}
                placeholder="Confirm your new password"
                autoComplete="new-password"
                required
              />
            </label>
          </>
        )}

        {error && <p className="error-message">{error}</p>}
        {message && <p className="success-message">{message}</p>}

        <button className="button" type="submit" disabled={loading}>
          {loading
            ? "Please wait..."
            : isResetMode
              ? "Reset Password"
              : "Send Reset Instructions"}
        </button>

        <p className="form-switch">
          Remembered your password?{" "}
          <button type="button" onClick={onBack}>
            Return to Sign In
          </button>
        </p>
      </form>
    </main>
  );
}
