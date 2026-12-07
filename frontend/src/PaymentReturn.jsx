import { useEffect, useState } from "react";
import {
  getAccessToken,
  verifyProductPayment,
} from "./api/client";

export default function PaymentReturn({ onBack, onLogin }) {
  const [loading, setLoading] = useState(true);
  const [payment, setPayment] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;

    async function verifyPayment() {
      const params = new URLSearchParams(window.location.search);

      const reference = params.get("tx_ref");
      const transactionId = params.get("transaction_id");

      if (!getAccessToken()) {
        if (active) {
          setError(
            "Please sign in with the account used to make this purchase before verifying your payment."
          );
          setLoading(false);
        }
        return;
      }

      if (!reference || !transactionId) {
        if (active) {
          setError(
            "The payment return did not include all the required transaction details. Please contact support with your payment reference if you were charged."
          );
          setLoading(false);
        }
        return;
      }

      try {
        const result = await verifyProductPayment(
          reference,
          transactionId
        );

        if (active) {
          setPayment(result);
        }
      } catch (err) {
        if (active) {
          setError(
            err.message ||
              "We could not verify this payment. Please try again."
          );
        }
      } finally {
        if (active) {
          setLoading(false);
        }
      }
    }

    verifyPayment();

    return () => {
      active = false;
    };
  }, []);

  const status = payment?.status?.toUpperCase();

  const successful = status === "SUCCESSFUL";

  return (
    <section className="form-page">
      <div className="form-intro">
        <span className="eyebrow">YOUNG CREATORS STUDIO</span>
        <h1>Payment Confirmation</h1>
        <p>
          Your Flutterwave transaction is being checked securely
          through BEARILLY.
        </p>
      </div>

      <div className="auth-form compact-form">
        {loading ? (
          <div className="empty-state">
            <h2>Verifying Your Payment...</h2>
            <p>
              Please wait while we confirm your transaction.
              Do not close this page.
            </p>
          </div>
        ) : error ? (
          <div className="profile-information">
            <strong>Verification needs attention</strong>
            <p>{error}</p>

            {!getAccessToken() && (
              <button
                className="button button-primary full-width"
                onClick={onLogin}
              >
                Sign In to Continue
              </button>
            )}
          </div>
        ) : payment ? (
          <div className="profile-information">
            <strong>
              {successful
                ? "Payment Confirmed"
                : "Payment Not Confirmed"}
            </strong>

            <p>
              {successful
                ? "Your payment has been verified successfully. Your purchase is now recorded."
                : `The current payment status is ${payment.status}. Your purchase has not been confirmed as successful.`}
            </p>

            <p>
              <strong>Product:</strong>{" "}
              {payment.product_title || "Young Creators product"}
            </p>

            <p>
              <strong>Payment Reference:</strong>{" "}
              {payment.reference}
            </p>

            <p>
              <strong>Amount:</strong>{" "}
              {payment.checkout_amount}{" "}
              {payment.checkout_currency}
            </p>

            <p>
              <strong>Status:</strong> {payment.status}
            </p>
          </div>
        ) : null}

        <button
          type="button"
          className="button button-outline button-large full-width"
          onClick={onBack}
          disabled={loading}
        >
          Return to Young Creators Studio
        </button>
      </div>
    </section>
  );
}