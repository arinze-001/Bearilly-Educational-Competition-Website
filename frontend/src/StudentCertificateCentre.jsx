
import { useCallback, useEffect, useState } from "react";
import {
  getMyCertificates,
  downloadMyCertificateBlob,
  getCertificateVerificationUrl,
} from "./api.js";

function getList(data) {
  if (Array.isArray(data)) return data;
  return Array.isArray(data?.results) ? data.results : [];
}

function formatIssuedDate(value) {
  if (!value) return "Date unavailable";

  const date = new Date(value);

  if (Number.isNaN(date.getTime())) {
    return "Date unavailable";
  }

  return new Intl.DateTimeFormat("en-GB", {
    day: "2-digit",
    month: "long",
    year: "numeric",
    timeZone: "Asia/Dubai",
  }).format(date);
}

function formatPercentage(value) {
  if (value === null || value === undefined || value === "") {
    return "Not available";
  }

  const number = Number(value);

  return Number.isFinite(number)
    ? `${number.toFixed(2)}%`
    : "Not available";
}

export default function StudentCertificateCentre() {
  const [certificates, setCertificates] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [successMessage, setSuccessMessage] = useState("");
  const [downloadingId, setDownloadingId] = useState(null);

  const loadCertificates = useCallback(async () => {
    setLoading(true);
    setError("");
    setSuccessMessage("");

    try {
      const data = await getMyCertificates();
      setCertificates(getList(data));
    } catch (loadError) {
      setError(
        loadError.message || "Unable to load your certificates."
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadCertificates();
  }, [loadCertificates]);

  async function handleDownload(certificate) {
    setDownloadingId(certificate.id);
    setError("");
    setSuccessMessage("");

    let downloadUrl = null;

    try {
      const blob = await downloadMyCertificateBlob(certificate.id);

      downloadUrl = window.URL.createObjectURL(blob);

      const link = document.createElement("a");
      link.href = downloadUrl;
      link.download = `${certificate.certificate_number || "BEARILLY-Certificate"}.pdf`;

      document.body.appendChild(link);
      link.click();
      link.remove();

      window.setTimeout(() => {
        if (downloadUrl) {
          window.URL.revokeObjectURL(downloadUrl);
        }
      }, 1500);

      setSuccessMessage(
        "Your certificate PDF download has started."
      );
    } catch (downloadError) {
      if (downloadUrl) {
        window.URL.revokeObjectURL(downloadUrl);
      }

      setError(
        downloadError.message || "Unable to download this certificate."
      );
    } finally {
      setDownloadingId(null);
    }
  }

  return (
    <section className="student-dashboard-section student-certificate-centre">
      <div className="student-dashboard-section-heading">
        <div>
          <span className="eyebrow">YOUR ACHIEVEMENTS</span>
          <h2>My Certificates</h2>
          <p>
            View your approved BEARILLY certificates, celebrate
            your achievements and download your official PDF copies.
          </p>
        </div>

        <button
          type="button"
          className="button button-outline"
          onClick={() => void loadCertificates()}
          disabled={loading}
        >
          {loading ? "Loading..." : "Refresh certificates"}
        </button>
      </div>

      {error && (
        <div className="alert alert-error" role="alert">
          {error}
        </div>
      )}

      {successMessage && (
        <div className="alert alert-success" role="status">
          {successMessage}
        </div>
      )}

      {loading ? (
        <article className="portal-card dashboard-section">
          <p>Loading your certificates...</p>
        </article>
      ) : certificates.length === 0 ? (
        <article className="portal-card dashboard-section">
          <h3>No issued certificates yet</h3>
          <p>
            Your approved and issued certificates will appear here.
            Keep checking this section for new achievements.
          </p>
        </article>
      ) : (
        <div className="student-dashboard-section-grid">
          {certificates.map((certificate) => {
            const hasMarks =
              certificate.marks_obtained !== null &&
              certificate.marks_obtained !== undefined &&
              certificate.total_marks !== null &&
              certificate.total_marks !== undefined;

            const title =
              certificate.award_title ||
              certificate.certificate_type_display ||
              "BEARILLY Certificate";

            return (
              <article
                className="portal-card dashboard-section student-certificate-card"
                key={certificate.id}
              >
                <div className="student-certificate-heading">
                  <div>
                    <span className="eyebrow">BEARILLY AWARD</span>
                    <h3>{title}</h3>
                  </div>

                  <span className="portal-status complete">
                    Approved · Valid
                  </span>
                </div>

                {certificate.examination_title && (
                  <p>
                    <strong>Examination:</strong>{" "}
                    {certificate.examination_title}
                  </p>
                )}

                {certificate.competition_name && (
                  <p>
                    <strong>Competition:</strong>{" "}
                    {certificate.competition_name}
                  </p>
                )}

                {certificate.category_name && (
                  <p>
                    <strong>Category:</strong>{" "}
                    {certificate.category_name}
                  </p>
                )}

                <div className="student-certificate-achievement">
                  <div>
                    <span>Achievement score</span>
                    <strong>
                      {formatPercentage(certificate.percentage)}
                    </strong>
                  </div>

                  {hasMarks && (
                    <div>
                      <span>Marks obtained</span>
                      <strong>
                        {certificate.marks_obtained} /{" "}
                        {certificate.total_marks}
                      </strong>
                    </div>
                  )}
                </div>

                <p>
                  <strong>Certificate number:</strong>
                  <br />
                  <span className="portal-muted">
                    {certificate.certificate_number}
                  </span>
                </p>

                <p>
                  <strong>Issue date:</strong>{" "}
                  {formatIssuedDate(certificate.issued_at)}
                </p>

                <div className="student-certificate-actions">
                  <button
                    type="button"
                    className="button button-primary"
                    onClick={() => void handleDownload(certificate)}
                    disabled={downloadingId === certificate.id}
                  >
                    {downloadingId === certificate.id
                      ? "Preparing PDF..."
                      : "Download Certificate"}
                  </button>

                  {certificate.reference && (
                    <a
                      className="button button-outline"
                      href={getCertificateVerificationUrl(
                        certificate.reference
                      )}
                      target="_blank"
                      rel="noopener noreferrer"
                    >
                      Verify Certificate
                    </a>
                  )}
                </div>

                <p className="portal-muted">
                  Your downloaded PDF contains the official certificate
                  and its QR verification code.
                </p>
              </article>
            );
          })}
        </div>
      )}
    </section>
  );
}
