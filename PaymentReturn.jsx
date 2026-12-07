
import { useEffect, useState } from "react";
import {
  verifyProductPayment,
  getPaymentStatus,
} from "./api/client";

function PaymentReturn({ onBack }) {
  const [loading, setLoading] = useState(true);
  const [payment, setPayment] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;

    async function verifyPayment() {
      setLoading(true);
      setError("");

      const params = new URLSearchParams(window.location.search);

      const reference =
        params.get("tx_ref") ||
        params.get("reference");

      const transactionId =
        params.get("transaction_id");

      if (!reference) {
        if (active) {
          setError(
            "The payment reference was not returned. Please check your payment history or contact BEARILLY support."
          );
          setLoading(false);
        }
        return;
      }

      try {
        let result;

        if (transactionId) {
          // The backend independently verifies the transaction
          // directly with Flutterwave before confirming payment.
          result = await verifyProductPayment(
            reference,
            transactionId
          );
        } else {
          // This only retrieves the existing backend payment record.
          // It does not treat the browser redirect as proof of payment.
          result = await getPaymentStatus(reference);
        }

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

  const status = String(payment?.status || "").toUpperCase();

  const isSuccessful = status === "SUCCESSFUL";
  const isPending =
    status === "PENDING" || status === "INITIALIZED";

  return (
    <section className="dashboard-page">
      <div className="form-page">
        <div className="form-intro">
          <span className="eyebrow">
            YOUNG CREATORS STUDIO
          </span>

          <h1>Payment Confirmation</h1>

          <p>
            Your payment is being checked securely by BEARILLY.
          </p>
        </div>

        <article className="competition-card">
          {loading ? (
            <div className="empty-state">
              <div className="feature-icon">⏳</div>
              <h2>Verifying Your Payment</h2>
              <p>
                Please wait while we confirm your transaction
                with the payment provider.
              </p>
            </div>
          ) : error ? (
            <div className="empty-state">
              <div className="feature-icon">⚠️</div>
              <h2>Verification Needs Attention</h2>
              <p>{error}</p>
              <p>
                Your payment has not been marked successful
                by this screen. Please check your payment
                status before attempting another purchase.
              </p>
            </div>
          ) : (
            <div className="empty-state">
              <div className="feature-icon">
                {isSuccessful
                  ? "✅"
                  : isPending
                    ? "⏳"
                    : "ℹ️"}
              </div>

              <h2>
                {isSuccessful
                  ? "Payment Confirmed"
                  : isPending
                    ? "Payment Still Processing"
                    : "Payment Not Completed"}
              </h2>

              <p>
                {isSuccessful
                  ? "Your payment has been verified successfully. Thank you for supporting Young Creators Studio."
                  : isPending
                    ? "Your payment is not yet confirmed. Please allow time for the provider to complete processing."
                    : "The payment record is not marked as successful. Please contact support if you believe you were charged."}
              </p>

              {payment?.product_title && (
                <p>
                  <strong>Product:</strong>{" "}
                  {payment.product_title}
                </p>
              )}

              {payment?.reference && (
                <p>
                  <strong>Payment Reference:</strong>{" "}
                  {payment.reference}
                </p>
              )}

              {payment?.checkout_amount && (
                <p>
                  <strong>Amount:</strong>{" "}
                  {payment.checkout_amount}{" "}
                  {payment.checkout_currency}
                </p>
              )}

              <p>
                <strong>Payment Status:</strong>{" "}
                {payment?.status || "Unknown"}
              </p>
            </div>
          )}

          <button
            type="button"
            className="button button-primary button-large full-width"
            onClick={onBack}
          >
            Return to Young Creators Studio
          </button>
        </article>
      </div>
    </section>
  );
}

export default PaymentReturn;
