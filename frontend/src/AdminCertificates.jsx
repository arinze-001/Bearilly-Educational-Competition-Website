import { useEffect, useState } from "react";
import {
  getAdminCertificates,
  approveCertificate,
  rejectCertificate,
  getEligibleCertificateResults,
  createCompletionCertificate,
} from "./api/client";

export default function AdminCertificates({ onBack }) {
  const [certificates, setCertificates] = useState([]);
  const [eligibleResults, setEligibleResults] = useState([]);
  const [selectedResult, setSelectedResult] = useState("");
  const [status, setStatus] = useState("PENDING");
  const [reasons, setReasons] = useState({});
  const [loading, setLoading] = useState(true);
  const [loadingEligible, setLoadingEligible] = useState(true);
  const [busyId, setBusyId] = useState(null);
  const [creating, setCreating] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  async function loadCertificates() {
    setLoading(true);
    setError("");

    try {
      const data = await getAdminCertificates(
        status ? { approval_status: status } : {}
      );

      setCertificates(
        Array.isArray(data) ? data : data?.results || []
      );
    } catch (err) {
      setError(err.message || "Could not load certificate applications.");
    } finally {
      setLoading(false);
    }
  }

  async function loadEligibleResults() {
    setLoadingEligible(true);

    try {
      const data = await getEligibleCertificateResults();

      setEligibleResults(
        Array.isArray(data) ? data : data?.results || []
      );
    } catch (err) {
      setError(err.message || "Could not load eligible examination results.");
    } finally {
      setLoadingEligible(false);
    }
  }

  useEffect(() => {
    loadCertificates();
  }, [status]);

  useEffect(() => {
    loadEligibleResults();
  }, []);

  async function handleCreateCertificate() {
    if (!selectedResult) {
      setError("Select an eligible examination result first.");
      return;
    }

    const selected = eligibleResults.find(
      (result) => String(result.id) === String(selectedResult)
    );

    if (!selected) {
      setError("The selected examination result is no longer available.");
      return;
    }

    if (!window.confirm(
      "Create a pending completion certificate application for this student?"
    )) {
      return;
    }

    setCreating(true);
    setError("");
    setMessage("");

    try {
      await createCompletionCertificate(Number(selectedResult));

      setMessage(
        "Certificate application created successfully. It is now awaiting administrator approval."
      );

      setSelectedResult("");

      await Promise.all([
        loadCertificates(),
        loadEligibleResults(),
      ]);
    } catch (err) {
      setError(err.message || "Could not create the certificate application.");
      await loadEligibleResults();
    } finally {
      setCreating(false);
    }
  }

  async function handleApprove(certificate) {
    if (certificate.certificate_type !== "COMPLETION") {
      setError("This certificate type must be processed through its existing Finale workflow.");
      return;
    }

    if (!window.confirm("Approve this certificate and generate its PDF?")) {
      return;
    }

    setBusyId(certificate.id);
    setError("");
    setMessage("");

    try {
      await approveCertificate(certificate.id);
      setMessage("Certificate approved and PDF generation completed.");
      await loadCertificates();
    } catch (err) {
      setError(err.message || "Certificate approval failed.");
    } finally {
      setBusyId(null);
    }
  }

  async function handleReject(certificate) {
    if (certificate.certificate_type !== "COMPLETION") {
      setError("This certificate type must be processed through its existing Finale workflow.");
      return;
    }

    const reason = (reasons[certificate.id] || "").trim();

    if (!reason) {
      setError("Enter a reason before rejecting the application.");
      return;
    }

    setBusyId(certificate.id);
    setError("");
    setMessage("");

    try {
      await rejectCertificate(certificate.id, reason);
      setMessage("Certificate application rejected.");
      setReasons((current) => ({ ...current, [certificate.id]: "" }));
      await loadCertificates();
    } catch (err) {
      setError(err.message || "Certificate rejection failed.");
    } finally {
      setBusyId(null);
    }
  }

  return (
    <section className="dashboard-page">
      <div className="dashboard-heading">
        <div>
          <span className="eyebrow">ADMINISTRATION</span>
          <h1>Certificates & Awards</h1>
          <p>Manage student certificates and examination achievements.</p>
        </div>

        <button className="button button-outline" onClick={onBack}>
          Back to Admin Dashboard
        </button>
      </div>

      {message && <p role="status">{message}</p>}
      {error && <p role="alert">{error}</p>}

      <div className="dashboard-card">
        <h2>Create Completion Certificate</h2>
        <p>
          Only students with passed and graded examination results
          are eligible.
        </p>

        {loadingEligible ? (
          <p>Loading eligible students...</p>
        ) : eligibleResults.length === 0 ? (
          <p>
            No eligible examination results are currently available.
            Students must pass and have their results graded first.
          </p>
        ) : (
          <>
            <label htmlFor="eligible-certificate-result">
              Select eligible student and examination
            </label>

            <select
              id="eligible-certificate-result"
              value={selectedResult}
              onChange={(event) => setSelectedResult(event.target.value)}
            >
              <option value="">Choose a student...</option>

              {eligibleResults.map((result) => (
                <option key={result.id} value={result.id}>
                  {result.student_name} | {result.student_registration_number}
                  {" | "}{result.competition} | {result.percentage}%
                </option>
              ))}
            </select>

            {selectedResult && (() => {
              const result = eligibleResults.find(
                (item) => String(item.id) === String(selectedResult)
              );

              if (!result) return null;

              return (
                <div className="dashboard-card">
                  <h3>Selected Examination Result</h3>
                  <p><strong>Student:</strong> {result.student_name}</p>
                  <p><strong>Registration:</strong> {result.student_registration_number}</p>
                  <p><strong>Competition:</strong> {result.competition}</p>
                  <p><strong>Category:</strong> {result.category}</p>
                  <p><strong>Percentage:</strong> {result.percentage}%</p>
                  <p><strong>Graded:</strong> {result.graded_at ? new Date(result.graded_at).toLocaleDateString() : "Not available"}</p>
                  <p><strong>Eligibility:</strong> Passed</p>
                </div>
              );
            })()}

            <button
              className="button button-primary"
              onClick={handleCreateCertificate}
              disabled={!selectedResult || creating}
            >
              {creating ? "Creating..." : "Create Certificate"}
            </button>
          </>
        )}

        <button
          className="button button-outline"
          onClick={loadEligibleResults}
          disabled={loadingEligible || creating}
        >
          Refresh Eligible Students
        </button>
      </div>

      <div className="dashboard-card">
        <div className="dashboard-heading">
          <div>
            <h2>Certificate Applications</h2>
            <p>Review completion certificate requests.</p>
          </div>

          <button
            className="button button-outline"
            onClick={loadCertificates}
            disabled={loading}
          >
            Refresh
          </button>
        </div>

        <div className="button-group">
          {["PENDING", "APPROVED", "REJECTED", ""].map((value) => (
            <button
              key={value || "ALL"}
              className={`button ${status === value ? "button-primary" : "button-outline"}`}
              onClick={() => setStatus(value)}
            >
              {value || "ALL"}
            </button>
          ))}
        </div>

        {loading && <p>Loading certificate applications...</p>}

        {!loading && certificates.length === 0 && (
          <p>No certificate applications found for this filter.</p>
        )}

        {!loading && certificates.map((certificate) => {
          const isCompletion = certificate.certificate_type === "COMPLETION";

          return (
            <article className="dashboard-card" key={certificate.id}>
              <h3>
                {certificate.certificate_type_display ||
                  certificate.certificate_type ||
                  "Certificate"}
              </h3>

              <p>
                Student: {certificate.student_username || "Not available"}
              </p>

              <p>
                Registration number: {certificate.student_registration_number || "Not available"}
              </p>

              <p>
                Certificate number: {certificate.certificate_number || "Pending"}
              </p>

              <p>
                Status: {certificate.approval_status_display || certificate.approval_status}
              </p>

              {!isCompletion && (
                <p>
                  This certificate is managed through the existing Finale workflow.
                </p>
              )}

              {isCompletion && certificate.approval_status === "PENDING" && (
                <div>
                  <button
                    className="button button-primary"
                    disabled={busyId === certificate.id}
                    onClick={() => handleApprove(certificate)}
                  >
                    {busyId === certificate.id
                      ? "Processing..."
                      : "Approve & Generate PDF"}
                  </button>

                  <div>
                    <label htmlFor={`reason-${certificate.id}`}>
                      Rejection reason
                    </label>

                    <textarea
                      id={`reason-${certificate.id}`}
                      value={reasons[certificate.id] || ""}
                      onChange={(event) =>
                        setReasons((current) => ({
                          ...current,
                          [certificate.id]: event.target.value,
                        }))
                      }
                      placeholder="Explain why this application is being rejected"
                      rows={3}
                    />

                    <button
                      className="button button-outline"
                      disabled={busyId === certificate.id}
                      onClick={() => handleReject(certificate)}
                    >
                      Reject Application
                    </button>
                  </div>
                </div>
              )}
            </article>
          );
        })}
      </div>
    </section>
  );
}
