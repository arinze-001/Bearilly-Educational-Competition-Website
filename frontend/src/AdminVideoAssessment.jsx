
import { useCallback, useEffect, useState } from "react";

import {
  API_BASE_URL,
  getAdminVideoSubmissions,
  runAIVideoAssessment,
  reviewVideoSubmission,
  getVideoReviewLogs,
} from "./api/client";

const STATUS_OPTIONS = [
  "ALL",
  "SUBMITTED",
  "AI_PROCESSING",
  "UNDER_REVIEW",
  "APPROVED",
  "REJECTED",
  "RESUBMISSION_REQUIRED",
];

const REVIEW_DECISIONS = [
  "APPROVED",
  "REJECTED",
  "RESUBMISSION_REQUIRED",
];

const RETRYABLE_AI_DECISIONS = ["ERROR", "PENDING"];

function getList(data) {
  return Array.isArray(data) ? data : data?.results || [];
}

function formatDate(value) {
  if (!value) return "Not available";

  const date = new Date(value);

  if (Number.isNaN(date.getTime())) return value;

  return new Intl.DateTimeFormat("en-GB", {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(date);
}

function getVideoUrl(submission) {
  if (!submission?.video_file) return "";

  if (/^https?:\/\//i.test(submission.video_file)) {
    return submission.video_file;
  }

  const origin = new URL(API_BASE_URL).origin;

  return `${origin}${
    submission.video_file.startsWith("/") ? "" : "/"
  }${submission.video_file}`;
}

function getStatusClass(status) {
  return String(status || "UNKNOWN")
    .toLowerCase()
    .replaceAll("_", "-");
}

function getErrorMessage(error, fallback) {
  return error?.message || fallback;
}

export default function AdminVideoAssessment({ onBack }) {
  const [submissions, setSubmissions] = useState([]);
  const [selectedId, setSelectedId] = useState("");
  const [selectedStatus, setSelectedStatus] = useState("ALL");

  const [reviewLogs, setReviewLogs] = useState([]);
  const [aiResult, setAiResult] = useState(null);

  const [reviewForm, setReviewForm] = useState({
    decision: "APPROVED",
    feedback: "",
  });

  const [loading, setLoading] = useState(true);
  const [runningAI, setRunningAI] = useState(false);
  const [reviewing, setReviewing] = useState(false);
  const [loadingLogs, setLoadingLogs] = useState(false);

  const [error, setError] = useState("");
  const [message, setMessage] = useState("");

  const selectedSubmission = submissions.find(
    (submission) => String(submission.id) === String(selectedId)
  );

  const aiAssessment = selectedSubmission?.ai_assessment || null;

  const aiDecision = String(
    aiAssessment?.decision || ""
  ).toUpperCase();

  const canRunAI =
    selectedSubmission?.status === "SUBMITTED" ||
    (
      selectedSubmission?.status === "AI_PROCESSING" &&
      RETRYABLE_AI_DECISIONS.includes(aiDecision)
    );

  const isRetry = selectedSubmission?.status === "AI_PROCESSING";

  /* =========================================
     LOAD ADMIN VIDEO SUBMISSIONS
  ========================================= */

  const loadSubmissions = useCallback(async () => {
    setLoading(true);
    setError("");

    try {
      const status =
        selectedStatus === "ALL" ? "" : selectedStatus;

      const data = await getAdminVideoSubmissions(status);
      const items = getList(data);

      setSubmissions(items);

      setSelectedId((previous) => {
        if (
          previous &&
          items.some((item) => String(item.id) === String(previous))
        ) {
          return previous;
        }

        return items.length ? String(items[0].id) : "";
      });

      return items;
    } catch (err) {
      setError(
        getErrorMessage(err, "Unable to load video submissions.")
      );

      return [];
    } finally {
      setLoading(false);
    }
  }, [selectedStatus]);

  /* =========================================
     LOAD REVIEW HISTORY
  ========================================= */

  const loadReviewLogs = useCallback(async (submissionId) => {
    if (!submissionId) {
      setReviewLogs([]);
      return;
    }

    setLoadingLogs(true);

    try {
      const data = await getVideoReviewLogs(submissionId);
      setReviewLogs(getList(data));
    } catch (err) {
      setError(
        getErrorMessage(err, "Unable to load video review history.")
      );
    } finally {
      setLoadingLogs(false);
    }
  }, []);

  /* =========================================
     INITIAL DATA LOADING
  ========================================= */

  useEffect(() => {
    loadSubmissions();
  }, [loadSubmissions]);

  useEffect(() => {
    setAiResult(null);
    setReviewLogs([]);

    if (selectedId) {
      loadReviewLogs(selectedId);
    }
  }, [selectedId, loadReviewLogs]);

  /* =========================================
     FORM HELPERS
  ========================================= */

  function updateReviewForm(field, value) {
    setReviewForm((previous) => ({
      ...previous,
      [field]: value,
    }));
  }

  /* =========================================
     RUN OR RETRY OPENAI ASSESSMENT
  ========================================= */

  async function handleRunAIAssessment() {
    if (!selectedSubmission || !canRunAI) return;

    const submissionId = selectedSubmission.id;

    const actionText = isRetry
      ? "Retry the OpenAI video assessment"
      : "Run the OpenAI video assessment";

    const confirmed = window.confirm(
      `${actionText} for this submission? This uses your connected OpenAI API and may incur API charges. The result will be advisory and will require human review.`
    );

    if (!confirmed) return;

    setError("");
    setMessage("");
    setAiResult(null);
    setRunningAI(true);

    try {
      const result = await runAIVideoAssessment(submissionId);

      setAiResult(result);

      setMessage(
        "OpenAI assessment completed successfully. The submission has been sent for human review."
      );

      await loadSubmissions();
      await loadReviewLogs(submissionId);
    } catch (err) {
      setError(
        getErrorMessage(
          err,
          "The OpenAI video assessment could not be completed."
        )
      );

      // Refresh so the latest backend error and retry state appear.
      await loadSubmissions();
    } finally {
      setRunningAI(false);
    }
  }

  /* =========================================
     FINAL HUMAN REVIEW
  ========================================= */

  async function handleHumanReview(event) {
    event.preventDefault();

    if (!selectedSubmission) return;

    if (selectedSubmission.status !== "UNDER_REVIEW") {
      setError(
        "This submission must be under review before a final human decision can be recorded."
      );
      return;
    }

    if (!reviewForm.feedback.trim()) {
      setError("Please enter reviewer feedback.");
      return;
    }

    const confirmed = window.confirm(
      `Confirm the human review decision: ${reviewForm.decision.replaceAll(
        "_",
        " "
      )}?`
    );

    if (!confirmed) return;

    setError("");
    setMessage("");
    setReviewing(true);

    const submissionId = selectedSubmission.id;

    try {
      await reviewVideoSubmission(
        submissionId,
        reviewForm.decision,
        reviewForm.feedback.trim()
      );

      setMessage("The human review decision has been saved.");

      setReviewForm({
        decision: "APPROVED",
        feedback: "",
      });

      await loadSubmissions();
      await loadReviewLogs(submissionId);
    } catch (err) {
      setError(
        getErrorMessage(err, "Unable to save the human review.")
      );
    } finally {
      setReviewing(false);
    }
  }

  /* =========================================
     REFRESH
  ========================================= */

  async function handleRefresh() {
    await loadSubmissions();

    if (selectedId) {
      await loadReviewLogs(selectedId);
    }
  }

  /* =========================================
     APPLICATION RENDER
  ========================================= */

  return (
    <section className="dashboard-page">
      <button
        type="button"
        className="button button-outline"
        onClick={onBack}
        style={{ marginBottom: "16px" }}
      >
        &larr; Back to Admin Dashboard
      </button>

      <div className="dashboard-heading">
        <div>
          <span className="eyebrow">BEARILLY ADMINISTRATION</span>
          <h1>Video Assessment &amp; Review Centre</h1>
          <p>
            Run AI-assisted video assessments, inspect results
            and complete final human reviews.
          </p>
        </div>

        <button
          type="button"
          className="button button-outline"
          onClick={handleRefresh}
          disabled={loading || runningAI}
        >
          {loading ? "Refreshing..." : "Refresh Submissions"}
        </button>
      </div>

      {message && (
        <div className="alert alert-success">{message}</div>
      )}

      {error && (
        <div className="alert alert-error">{error}</div>
      )}

      <div className="video-information">
        <h2>AI assessment and review governance</h2>
        <p>
          OpenAI analyses representative frames extracted from
          uploaded videos. It does not assess audio or unseen
          portions of a video. AI scores are preliminary and
          advisory. An authorised human reviewer must make
          the final competition decision.
        </p>
        <p>
          Running or retrying an assessment uses your connected
          OpenAI API and may incur API charges.
        </p>
      </div>

      {/* SUBMISSION LIST */}

      <div className="video-form-card">
        <div className="video-list-heading">
          <div>
            <h2>Student Video Submissions</h2>
            <p>
              {submissions.length} submission(s) in the selected view.
            </p>
          </div>

          <label>
            Filter by status
            <select
              value={selectedStatus}
              onChange={(event) =>
                setSelectedStatus(event.target.value)
              }
            >
              {STATUS_OPTIONS.map((status) => (
                <option key={status} value={status}>
                  {status === "ALL"
                    ? "All statuses"
                    : status.replaceAll("_", " ")}
                </option>
              ))}
            </select>
          </label>
        </div>

        {loading && <p>Loading video submissions...</p>}

        {!loading && submissions.length === 0 && (
          <div className="video-empty-state">
            <h3>No submissions found</h3>
            <p>
              There are no video submissions in this status filter.
            </p>
          </div>
        )}

        {!loading && submissions.length > 0 && (
          <label>
            Select a submission
            <select
              value={selectedId}
              onChange={(event) => setSelectedId(event.target.value)}
            >
              {submissions.map((submission) => (
                <option
                  key={submission.id}
                  value={String(submission.id)}
                >
                  #{submission.id} - {submission.title} (
                  {submission.status?.replaceAll("_", " ")})
                </option>
              ))}
            </select>
          </label>
        )}
      </div>

      {selectedSubmission && (
        <>
          {/* SELECTED SUBMISSION */}

          <article className="video-submission-card">
            <div className="video-submission-header">
              <div>
                <span className="video-submission-id">
                  Submission #{selectedSubmission.id}
                </span>

                <h2>{selectedSubmission.title}</h2>

                <p>
                  {selectedSubmission.competition_name ||
                    selectedSubmission.competition ||
                    "Competition not available"}
                </p>
              </div>

              <span
                className={`video-status ${getStatusClass(
                  selectedSubmission.status
                )}`}
              >
                {selectedSubmission.status?.replaceAll("_", " ")}
              </span>
            </div>

            <div className="video-submission-details">
              <p>
                <strong>Student registration number:</strong>{" "}
                {selectedSubmission.student_registration_number ||
                  "Not available"}
              </p>

              <p>
                <strong>Submitted:</strong>{" "}
                {formatDate(selectedSubmission.submitted_at)}
              </p>

              <p>
                <strong>Duration:</strong>{" "}
                {selectedSubmission.duration_seconds ?? 0} seconds
              </p>
            </div>

            {selectedSubmission.description && (
              <p>{selectedSubmission.description}</p>
            )}

            {getVideoUrl(selectedSubmission) && (
              <video
                className="student-submission-player"
                controls
                preload="metadata"
                src={getVideoUrl(selectedSubmission)}
              >
                Your browser does not support video playback.
              </video>
            )}

            {selectedSubmission.external_video_url && (
              <p>
                <a
                  href={selectedSubmission.external_video_url}
                  target="_blank"
                  rel="noreferrer"
                >
                  Open External Video
                </a>
              </p>
            )}

            {selectedSubmission.reviewer_feedback && (
              <div className="video-feedback-panel">
                <h3>Previous Reviewer Feedback</h3>
                <p>{selectedSubmission.reviewer_feedback}</p>
              </div>
            )}

            {/* AI ASSESSMENT STATUS AND ERROR */}

            {selectedSubmission.status === "AI_PROCESSING" && (
              <div className="video-information">
                <h3>AI Assessment Status</h3>

                <p>
                  <strong>Assessment decision:</strong>{" "}
                  {aiAssessment?.decision
                    ? aiAssessment.decision.replaceAll("_", " ")
                    : "Assessment record unavailable"}
                </p>

                {aiAssessment?.provider && (
                  <p>
                    <strong>Provider:</strong>{" "}
                    {aiAssessment.provider}
                  </p>
                )}

                {aiAssessment?.model_version && (
                  <p>
                    <strong>Model:</strong>{" "}
                    {aiAssessment.model_version}
                  </p>
                )}

                {aiAssessment?.assessed_at && (
                  <p>
                    <strong>Last assessment attempt:</strong>{" "}
                    {formatDate(aiAssessment.assessed_at)}
                  </p>
                )}

                {aiAssessment?.error_message && (
                  <div className="video-feedback-panel">
                    <h3>Assessment Error</h3>
                    <p>{aiAssessment.error_message}</p>
                  </div>
                )}

                {aiDecision === "PENDING" && (
                  <p>
                    The assessment was prepared but has no completed
                    result. An administrator can retry it.
                  </p>
                )}

                {aiDecision === "ERROR" && (
                  <p>
                    The previous assessment failed. An administrator
                    can retry it after checking the error above.
                  </p>
                )}

                {!canRunAI && (
                  <p>
                    This submission does not currently have an
                    eligible assessment retry state.
                  </p>
                )}
              </div>
            )}

            {/* RUN OR RETRY AI ASSESSMENT */}

            {canRunAI && (
              <div className="video-form-card">
                <h3>
                  {isRetry
                    ? "Retry OpenAI Video Assessment"
                    : "OpenAI Video Assessment"}
                </h3>

                <p>
                  {isRetry
                    ? "Retry the incomplete or failed assessment using the connected OpenAI service."
                    : "Run the connected OpenAI assessment service. The backend extracts representative frames and evaluates them against the configured rubric."}
                </p>

                <p>
                  The result is advisory and must still receive
                  human review.
                </p>

                <button
                  type="button"
                  className="button button-primary"
                  disabled={runningAI || loading}
                  onClick={handleRunAIAssessment}
                >
                  {runningAI
                    ? "Running OpenAI Assessment..."
                    : isRetry
                      ? "Retry AI Assessment"
                      : "Run AI Assessment"}
                </button>
              </div>
            )}

            {/* HUMAN REVIEW AVAILABILITY */}

            {selectedSubmission.status === "UNDER_REVIEW" && (
              <div className="video-information">
                <h3>AI Assessment Completed</h3>
                <p>
                  This submission is awaiting its final authorised
                  human review.
                </p>
              </div>
            )}
          </article>

          {/* STORED AI ASSESSMENT RESULT */}

          {aiAssessment && (
            <div className="video-form-card">
              <h2>Stored AI Assessment</h2>

              <div className="video-submission-details">
                <p>
                  <strong>Assessment ID:</strong>{" "}
                  {aiAssessment.id ?? "Not available"}
                </p>

                <p>
                  <strong>Provider:</strong>{" "}
                  {aiAssessment.provider || "Not available"}
                </p>

                <p>
                  <strong>Model:</strong>{" "}
                  {aiAssessment.model_version || "Not available"}
                </p>

                <p>
                  <strong>Preliminary score:</strong>{" "}
                  {aiAssessment.score ?? "Not available"} / 100
                </p>

                <p>
                  <strong>AI decision:</strong>{" "}
                  {String(
                    aiAssessment.decision || "Not available"
                  ).replaceAll("_", " ")}
                </p>

                <p>
                  <strong>Assessed:</strong>{" "}
                  {formatDate(aiAssessment.assessed_at)}
                </p>
              </div>

              {aiAssessment.error_message && (
                <div className="video-feedback-panel">
                  <h3>Assessment Error Details</h3>
                  <p>{aiAssessment.error_message}</p>
                </div>
              )}

              {aiAssessment.assessment_details && (
                <details>
                  <summary>View complete AI assessment details</summary>
                  <pre>
                    {JSON.stringify(
                      aiAssessment.assessment_details,
                      null,
                      2
                    )}
                  </pre>
                </details>
              )}
            </div>
          )}

          {/* LATEST AI RESULT FROM THIS SESSION */}

          {aiResult && (
            <div className="video-form-card">
              <h2>Latest AI Assessment Response</h2>

              <div className="video-submission-details">
                <p>
                  <strong>Assessment ID:</strong>{" "}
                  {aiResult.assessment_id ?? "Not available"}
                </p>

                <p>
                  <strong>Submission ID:</strong>{" "}
                  {aiResult.submission_id ?? "Not available"}
                </p>

                <p>
                  <strong>Provider:</strong>{" "}
                  {aiResult.provider ?? "Not available"}
                </p>

                <p>
                  <strong>Model:</strong>{" "}
                  {aiResult.model_version ?? "Not available"}
                </p>

                <p>
                  <strong>Preliminary score:</strong>{" "}
                  {aiResult.score ?? "Not available"} / 100
                </p>

                <p>
                  <strong>AI decision:</strong>{" "}
                  {String(
                    aiResult.decision || "Not available"
                  ).replaceAll("_", " ")}
                </p>

                <p>
                  <strong>Submission status:</strong>{" "}
                  {String(
                    aiResult.status || "Not available"
                  ).replaceAll("_", " ")}
                </p>

                <p>
                  <strong>Human review required:</strong>{" "}
                  {aiResult.human_review_required ? "Yes" : "No"}
                </p>
              </div>

              <div className="video-feedback-panel">
                <h3>Important</h3>
                <p>
                  This is an AI-generated preliminary assessment.
                  It is not an official competition result.
                  An authorised human reviewer must inspect
                  the submission and make the final decision.
                </p>
              </div>

              <details>
                <summary>View complete AI response</summary>
                <pre>
                  {JSON.stringify(aiResult, null, 2)}
                </pre>
              </details>
            </div>
          )}

          {/* FINAL HUMAN REVIEW */}

          <div className="video-form-card">
            <h2>Final Human Review</h2>

            {selectedSubmission.status !== "UNDER_REVIEW" ? (
              <p>
                Human review decisions are available when the
                submission status is UNDER REVIEW. Current status:{" "}
                <strong>
                  {selectedSubmission.status?.replaceAll("_", " ")}
                </strong>
              </p>
            ) : (
              <form onSubmit={handleHumanReview}>
                <label>
                  Final Decision
                  <select
                    value={reviewForm.decision}
                    onChange={(event) =>
                      updateReviewForm("decision", event.target.value)
                    }
                  >
                    {REVIEW_DECISIONS.map((decision) => (
                      <option key={decision} value={decision}>
                        {decision.replaceAll("_", " ")}
                      </option>
                    ))}
                  </select>
                </label>

                <label>
                  Reviewer Feedback
                  <textarea
                    required
                    rows="5"
                    value={reviewForm.feedback}
                    onChange={(event) =>
                      updateReviewForm("feedback", event.target.value)
                    }
                    placeholder="Enter the human review decision and feedback"
                  />
                </label>

                <button
                  type="submit"
                  className="button button-primary"
                  disabled={reviewing}
                >
                  {reviewing
                    ? "Saving Review..."
                    : "Save Final Human Review"}
                </button>
              </form>
            )}
          </div>

          {/* REVIEW HISTORY */}

          <div className="video-form-card">
            <h2>Review History</h2>

            {loadingLogs && <p>Loading review history...</p>}

            {!loadingLogs && reviewLogs.length === 0 && (
              <p>
                No review history is available for this submission.
              </p>
            )}

            {!loadingLogs &&
              reviewLogs.map((log) => (
                <article
                  className="video-feedback-panel"
                  key={log.id}
                >
                  <p>
                    <strong>Action:</strong>{" "}
                    {log.previous_status || "Created"} {"->"}{" "}
                    {log.new_status || "Updated"}
                  </p>

                  {log.feedback && <p>{log.feedback}</p>}

                  <p>
                    <strong>Reviewer:</strong>{" "}
                    {log.reviewer_username ||
                      log.reviewer ||
                      "System"}
                  </p>

                  <p>
                    <strong>Date:</strong>{" "}
                    {formatDate(log.created_at)}
                  </p>
                </article>
              ))}
          </div>
        </>
      )}
    </section>
  );
}
