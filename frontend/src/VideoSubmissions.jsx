
import { useCallback, useEffect, useState } from "react";
import {
  API_BASE_URL,
  getVideoSubmissions,
  createVideoSubmission,
  submitVideoSubmission,
  getVideoAssessment,
  getCompetitions,
} from "./api/client";
import "./VideoSubmissions.css";

const initialForm = {
  competition_id: "",
  title: "",
  description: "",
  external_video_url: "",
  duration_seconds: "0",
};

const ASSESSMENT_STATUSES = [
  "SUBMITTED",
  "AI_PROCESSING",
  "UNDER_REVIEW",
];

function getList(data) {
  return Array.isArray(data) ? data : data?.results || [];
}

function formatDate(value) {
  if (!value) return "Not yet submitted";

  const date = new Date(value);

  if (Number.isNaN(date.getTime())) return value;

  return new Intl.DateTimeFormat("en-GB", {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(date);
}

function getStatusClass(status) {
  return String(status || "DRAFT")
    .toLowerCase()
    .replaceAll("_", "-");
}

function getAssessmentLabel(decision) {
  const labels = {
    PENDING: "Awaiting AI assessment",
    QUALIFIED: "AI assessment: Qualified",
    NOT_QUALIFIED: "AI assessment: Not qualified",
    NEEDS_HUMAN_REVIEW: "Awaiting human review",
    ERROR: "AI assessment encountered an error",
  };

  return labels[decision] || decision || "Not available";
}

function getVideoUrl(submission) {
  if (!submission.video_file) return "";

  const mediaUrl = submission.video_file;

  if (/^https?:\/\//i.test(mediaUrl)) {
    return mediaUrl;
  }

  const apiOrigin = new URL(API_BASE_URL).origin;

  return `${apiOrigin}${mediaUrl.startsWith("/") ? "" : "/"}${mediaUrl}`;
}

function formatAssessmentDetails(details) {
  if (!details) return null;

  if (typeof details === "string") {
    return details;
  }

  return JSON.stringify(details, null, 2);
}

export default function VideoSubmissions({ onBack }) {
  const [submissions, setSubmissions] = useState([]);
  const [competitions, setCompetitions] = useState([]);
  const [assessmentResults, setAssessmentResults] = useState({});
  const [loadingAssessments, setLoadingAssessments] = useState({});
  const [form, setForm] = useState(initialForm);
  const [videoFile, setVideoFile] = useState(null);
  const [sourceType, setSourceType] = useState("file");

  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [submittingId, setSubmittingId] = useState(null);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");

  const loadPageData = useCallback(async () => {
    setLoading(true);
    setError("");

    try {
      const [submissionData, competitionData] = await Promise.all([
        getVideoSubmissions(),
        getCompetitions(),
      ]);

      const submissionList = getList(submissionData);

      setSubmissions(submissionList);

      setCompetitions(
        getList(competitionData).filter(
          (competition) => competition.is_published
        )
      );

      return submissionList;
    } catch (err) {
      setError(err.message || "Unable to load video submissions.");
      return [];
    } finally {
      setLoading(false);
    }
  }, []);

  const loadAssessment = useCallback(async (submissionId, force = false) => {
    if (loadingAssessments[submissionId] && !force) {
      return;
    }

    setLoadingAssessments((previous) => ({
      ...previous,
      [submissionId]: true,
    }));

    try {
      const result = await getVideoAssessment(submissionId);

      setAssessmentResults((previous) => ({
        ...previous,
        [submissionId]: result,
      }));
    } catch (err) {
      if (/404|not available/i.test(err.message || "")) {
        setAssessmentResults((previous) => ({
          ...previous,
          [submissionId]: null,
        }));
      } else {
        setAssessmentResults((previous) => ({
          ...previous,
          [submissionId]: {
            error: err.message || "Unable to load assessment information.",
          },
        }));
      }
    } finally {
      setLoadingAssessments((previous) => ({
        ...previous,
        [submissionId]: false,
      }));
    }
  }, [loadingAssessments]);

  useEffect(() => {
    loadPageData();
  }, [loadPageData]);

  useEffect(() => {
    submissions.forEach((submission) => {
      if (
        ASSESSMENT_STATUSES.includes(submission.status) &&
        assessmentResults[submission.id] === undefined &&
        !loadingAssessments[submission.id]
      ) {
        loadAssessment(submission.id);
      }
    });
  }, [
    submissions,
    assessmentResults,
    loadingAssessments,
    loadAssessment,
  ]);

  function updateForm(field, value) {
    setForm((previous) => ({
      ...previous,
      [field]: value,
    }));
  }

  async function handleCreate(event) {
    event.preventDefault();
    setError("");
    setMessage("");

    if (!form.competition_id) {
      setError("Please select a competition.");
      return;
    }

    if (!form.title.trim()) {
      setError("Please enter a video title.");
      return;
    }

    if (sourceType === "file" && !videoFile) {
      setError("Please select a video file.");
      return;
    }

    if (sourceType === "url" && !form.external_video_url.trim()) {
      setError("Please enter your video URL.");
      return;
    }

    setSaving(true);

    try {
      const data = new FormData();

      data.append("competition_id", form.competition_id);
      data.append("title", form.title.trim());
      data.append("description", form.description);
      data.append("duration_seconds", form.duration_seconds || "0");

      if (sourceType === "file") {
        data.append("video_file", videoFile);
      } else {
        data.append(
          "external_video_url",
          form.external_video_url.trim()
        );
      }

      await createVideoSubmission(data);

      setForm(initialForm);
      setVideoFile(null);
      setSourceType("file");

      const fileInput = document.getElementById(
        "bearilly-video-file"
      );

      if (fileInput) {
        fileInput.value = "";
      }

      setMessage(
        "Your video has been saved as a draft. Submit it when you are ready."
      );

      await loadPageData();
    } catch (err) {
      setError(err.message || "Unable to create video submission.");
    } finally {
      setSaving(false);
    }
  }

  async function handleSubmit(submissionId) {
    const confirmed = window.confirm(
      "Submit this video for assessment? You may not be able to edit it afterwards."
    );

    if (!confirmed) return;

    setError("");
    setMessage("");
    setSubmittingId(submissionId);

    try {
      await submitVideoSubmission(submissionId);

      setAssessmentResults((previous) => ({
        ...previous,
        [submissionId]: undefined,
      }));

      setMessage(
        "Your video has been submitted successfully. It is now awaiting the assessment workflow."
      );

      const updatedSubmissions = await loadPageData();

      const updatedSubmission = updatedSubmissions.find(
        (item) => item.id === submissionId
      );

      if (
        updatedSubmission &&
        ASSESSMENT_STATUSES.includes(updatedSubmission.status)
      ) {
        await loadAssessment(submissionId, true);
      }
    } catch (err) {
      setError(err.message || "Unable to submit this video.");
    } finally {
      setSubmittingId(null);
    }
  }

  async function handleRefreshAssessment(submissionId) {
    await loadAssessment(submissionId, true);
  }

  return (
    <section className="video-submissions-page">
      <div className="video-page-heading">
        <div>
          <span className="eyebrow">BEARILLY STUDENT PORTAL</span>
          <h1>Video Submissions</h1>
          <p>
            Upload your competition video and track its assessment
            and review progress.
          </p>
        </div>

        <button
          type="button"
          className="button button-outline"
          onClick={onBack}
        >
          Back to Dashboard
        </button>
      </div>

      {message && (
        <div className="alert alert-success">{message}</div>
      )}

      {error && (
        <div className="alert alert-error">{error}</div>
      )}

      <div className="video-information">
        <h2>Before you submit</h2>

        <ul>
          <li>Select a published competition.</li>
          <li>Upload a video or provide an external video URL.</li>
          <li>Save your submission as a draft.</li>
          <li>Submit your draft when you are ready.</li>
          <li>Track AI assessment and human review updates here.</li>
        </ul>
      </div>

      <div className="video-form-card">
        <h2>Create a Video Submission</h2>

        <form onSubmit={handleCreate}>
          <label>
            Competition

            <select
              required
              value={form.competition_id}
              onChange={(event) =>
                updateForm("competition_id", event.target.value)
              }
            >
              <option value="">Select a published competition</option>

              {competitions.map((competition) => (
                <option
                  key={competition.id}
                  value={competition.id}
                >
                  {competition.name}
                </option>
              ))}
            </select>
          </label>

          <label>
            Video Title

            <input
              required
              maxLength="255"
              value={form.title}
              onChange={(event) =>
                updateForm("title", event.target.value)
              }
              placeholder="Enter your video title"
            />
          </label>

          <label>
            Description

            <textarea
              rows="4"
              value={form.description}
              onChange={(event) =>
                updateForm("description", event.target.value)
              }
              placeholder="Describe your video"
            />
          </label>

          <div className="video-source-selector">
            <span>Video Source</span>

            <div className="video-source-options">
              <label>
                <input
                  type="radio"
                  name="video-source"
                  checked={sourceType === "file"}
                  onChange={() => setSourceType("file")}
                />
                Upload Video
              </label>

              <label>
                <input
                  type="radio"
                  name="video-source"
                  checked={sourceType === "url"}
                  onChange={() => setSourceType("url")}
                />
                External Video URL
              </label>
            </div>
          </div>

          {sourceType === "file" ? (
            <label>
              Select Video File (Maximum 100 MB)

              <input
                id="bearilly-video-file"
                type="file"
                accept="video/*"
                required
                onChange={(event) =>
                  setVideoFile(event.target.files?.[0] || null)
                }
              />

              {videoFile && (
                <small>
                  Selected: {videoFile.name} (
                  {(videoFile.size / (1024 * 1024)).toFixed(2)} MB)
                </small>
              )}
            </label>
          ) : (
            <label>
              External Video URL

              <input
                type="url"
                required
                value={form.external_video_url}
                onChange={(event) =>
                  updateForm("external_video_url", event.target.value)
                }
                placeholder="https://example.com/my-video"
              />
            </label>
          )}

          <label>
            Video Duration (Seconds)

            <input
              type="number"
              min="0"
              value={form.duration_seconds}
              onChange={(event) =>
                updateForm("duration_seconds", event.target.value)
              }
            />
          </label>

          <button
            type="submit"
            className="button button-primary button-large"
            disabled={saving || competitions.length === 0}
          >
            {saving ? "Saving Video..." : "Save Video as Draft"}
          </button>

          {competitions.length === 0 && !loading && (
            <p className="video-muted">
              No published competitions are currently available.
            </p>
          )}
        </form>
      </div>

      <div className="video-list-section">
        <div className="video-list-heading">
          <div>
            <h2>My Video Submissions</h2>
            <p>Videos submitted through your student account.</p>
          </div>

          <button
            type="button"
            className="button button-outline"
            onClick={loadPageData}
            disabled={loading}
          >
            Refresh
          </button>
        </div>

        {loading && <p>Loading your video submissions...</p>}

        {!loading && submissions.length === 0 && (
          <div className="video-empty-state">
            <h3>No video submissions yet</h3>
            <p>
              Your uploaded competition videos will appear here.
            </p>
          </div>
        )}

        <div className="video-submission-list">
          {submissions.map((submission) => {
            const videoUrl = getVideoUrl(submission);
            const assessment = assessmentResults[submission.id];

            const canSubmit = [
              "DRAFT",
              "RESUBMISSION_REQUIRED",
            ].includes(submission.status);

            const showAssessment = ASSESSMENT_STATUSES.includes(
              submission.status
            );

            const assessmentDetails = formatAssessmentDetails(
              assessment?.assessment_details
            );

            return (
              <article
                className="video-submission-card"
                key={submission.id}
              >
                <div className="video-submission-header">
                  <div>
                    <span className="video-submission-id">
                      Submission #{submission.id}
                    </span>

                    <h3>{submission.title}</h3>

                    <p>
                      {submission.competition_name ||
                        submission.competition}
                    </p>
                  </div>

                  <span
                    className={`video-status ${getStatusClass(
                      submission.status
                    )}`}
                  >
                    {String(submission.status || "").replaceAll(
                      "_",
                      " "
                    )}
                  </span>
                </div>

                {videoUrl && (
                  <video
                    className="student-submission-player"
                    controls
                    preload="metadata"
                    src={videoUrl}
                  >
                    Your browser does not support video playback.
                  </video>
                )}

                {submission.external_video_url && (
                  <p>
                    <a
                      href={submission.external_video_url}
                      target="_blank"
                      rel="noreferrer"
                    >
                      Open External Video
                    </a>
                  </p>
                )}

                {submission.description && (
                  <p>{submission.description}</p>
                )}

                <div className="video-submission-details">
                  <p>
                    <strong>Created:</strong>{" "}
                    {formatDate(submission.created_at)}
                  </p>

                  <p>
                    <strong>Submitted:</strong>{" "}
                    {formatDate(submission.submitted_at)}
                  </p>

                  {submission.duration_seconds > 0 && (
                    <p>
                      <strong>Duration:</strong>{" "}
                      {submission.duration_seconds} seconds
                    </p>
                  )}
                </div>

                {canSubmit && (
                  <button
                    type="button"
                    className="button button-primary"
                    disabled={submittingId === submission.id}
                    onClick={() => handleSubmit(submission.id)}
                  >
                    {submittingId === submission.id
                      ? "Submitting..."
                      : "Submit Video for Assessment"}
                  </button>
                )}

                {showAssessment && (
                  <div className="video-assessment-panel">
                    <div className="video-list-heading">
                      <h4>Assessment Progress</h4>

                      <button
                        type="button"
                        className="button button-outline"
                        disabled={Boolean(
                          loadingAssessments[submission.id]
                        )}
                        onClick={() =>
                          handleRefreshAssessment(submission.id)
                        }
                      >
                        {loadingAssessments[submission.id]
                          ? "Checking..."
                          : "Refresh Assessment"}
                      </button>
                    </div>

                    {loadingAssessments[submission.id] &&
                      !assessment && (
                        <p>Checking assessment status...</p>
                      )}

                    {assessment?.error && (
                      <p className="alert alert-error">
                        {assessment.error}
                      </p>
                    )}

                    {assessment && !assessment.error && (
                      <>
                        <p>
                          <strong>
                            {getAssessmentLabel(assessment.decision)}
                          </strong>
                        </p>

                        {assessment.score !== null &&
                          assessment.score !== undefined && (
                            <p>
                              <strong>AI Score:</strong>{" "}
                              {assessment.score}/100
                            </p>
                          )}

                        {assessment.provider && (
                          <p>
                            <strong>Assessment Provider:</strong>{" "}
                            {assessment.provider}
                          </p>
                        )}

                        {assessment.model_version && (
                          <p>
                            <strong>Model:</strong>{" "}
                            {assessment.model_version}
                          </p>
                        )}

                        {assessment.assessed_at && (
                          <p>
                            <strong>Assessment Date:</strong>{" "}
                            {formatDate(assessment.assessed_at)}
                          </p>
                        )}

                        {assessment.error_message && (
                          <p>{assessment.error_message}</p>
                        )}

                        {assessmentDetails && (
                          <details>
                            <summary>Assessment Details</summary>
                            <pre>{assessmentDetails}</pre>
                          </details>
                        )}
                      </>
                    )}

                    {!assessment &&
                      !loadingAssessments[submission.id] && (
                        <p>
                          No AI assessment record is available yet.
                          Your video is awaiting the assessment workflow.
                        </p>
                      )}

                    <p className="video-muted">
                      AI assessment results are advisory and subject
                      to human review. Final decisions are made by
                      authorised human reviewers.
                    </p>
                  </div>
                )}

                {submission.reviewer_feedback && (
                  <div className="video-feedback-panel">
                    <h4>Reviewer Feedback</h4>
                    <p>{submission.reviewer_feedback}</p>
                  </div>
                )}

                {submission.reviewed_at && (
                  <p>
                    <strong>Reviewed:</strong>{" "}
                    {formatDate(submission.reviewed_at)}
                  </p>
                )}
              </article>
            );
          })}
        </div>
      </div>
    </section>
  );
}
