import { useEffect, useState } from "react";
import {
  getMyCertificates,
  downloadMyCertificate,
} from "./api/client";

export default function StudentCertificates() {
  const [certificates, setCertificates] = useState([]);
  const [loading, setLoading] = useState(true);
  const [busyId, setBusyId] = useState(null);
  const [error, setError] = useState("");

  async function loadCertificates() {
    setLoading(true);
    setError("");

    try {
      const data = await getMyCertificates();
      setCertificates(
        Array.isArray(data) ? data : data?.results || []
      );
    } catch (err) {
      setError(err.message || "Could not load your certificates.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadCertificates();
  }, []);

  async function handleDownload(certificate) {
    setBusyId(certificate.id);
    setError("");

    try {
      const blob = await downloadMyCertificate(certificate.id);
      const url = window.URL.createObjectURL(blob);
      const link = document.createElement("a");

      link.href = url;
      link.download = `${certificate.certificate_number || "BEARILLY-Certificate"}.pdf`;
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.URL.revokeObjectURL(url);
    } catch (err) {
      setError(err.message || "Certificate download failed.");
    } finally {
      setBusyId(null);
    }
  }

  return (
    <section className="dashboard-page">
      <div className="dashboard-heading">
        <div>
          <span className="eyebrow">STUDENT SERVICES</span>
          <h2>My Certificates</h2>
          <p>Track your certificate applications and download approved certificates.</p>
        </div>
        <button className="button button-outline" onClick={loadCertificates}>
          Refresh
        </button>
      </div>

      {error && <p role="alert">{error}</p>}

      {loading ? (
        <p>Loading your certificates...</p>
      ) : certificates.length === 0 ? (
        <p>You do not have any certificate applications yet.</p>
      ) : (
        <div className="dashboard-grid">
          {certificates.map((certificate) => (
            <article className="dashboard-card" key={certificate.id}>
              <h3>{certificate.certificate_type_display || certificate.certificate_type || "Certificate"}</h3>
              <p><strong>Certificate number:</strong> {certificate.certificate_number || "Pending approval"}</p>
              <p><strong>Status:</strong> {certificate.approval_status_display || certificate.approval_status}</p>

              {certificate.rejection_reason && (
                <p><strong>Reason:</strong> {certificate.rejection_reason}</p>
              )}

              {certificate.approval_status === "APPROVED" && certificate.is_valid && (
                <button
                  className="button button-primary"
                  disabled={busyId === certificate.id}
                  onClick={() => handleDownload(certificate)}
                >
                  {busyId === certificate.id ? "Preparing PDF..." : "Download Certificate"}
                </button>
              )}
            </article>
          ))}
        </div>
      )}
    </section>
  );
}
