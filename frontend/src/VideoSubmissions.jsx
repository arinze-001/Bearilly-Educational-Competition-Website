import { useEffect, useState } from "react";
import {
  createVideoSubmission,
  getPrivateVideoBlob,
  getVideoSubmissions,
} from "./api.js";
import "./VideoSubmissions.css";

const MAX_VIDEO_UPLOAD_BYTES = 100 * 1024 * 1024;

function getList(data) {
  return Array.isArray(data) ? data : data?.results || [];
}

function getStatusClass(status) {
  return String(status || "pending").toLowerCase();
}

export default function VideoSubmissions({ currentStage, onBack }) {
  const [submissions, setSubmissions] = useState([]);
  const [pitch, setPitch] = useState("");
  const [videoFile, setVideoFile] = useState(null);
  const [videoUrl, setVideoUrl] = useState("");
  const [privateVideo, setPrivateVideo] = useState(null);
  const [sourceType, setSourceType] = useState("file");
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");

  async function loadSubmissions() {
    setLoading(true);
    setError("");

    try {
      setSubmissions(getList(await getVideoSubmissions()));
    } catch (err) {
      setError(err.message || "Unable to load your video submissions.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    let active = true;
    getVideoSubmissions()
      .then((data) => {
        if (active) setSubmissions(getList(data));
      })
      .catch((err) => {
        if (active) {
          setError(err.message || "Unable to load your video submissions.");
        }
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, []);

  useEffect(
    () => () => {
      if (privateVideo) URL.revokeObjectURL(privateVideo.url);
    },
    [privateVideo]
  );

  async function handleCreate(event) {
    event.preventDefault();
    setError("");
    setMessage("");

    if (sourceType === "file" && !videoFile) {
      setError("Please select a video file.");
      return;
    }
    if (videoFile && videoFile.size > MAX_VIDEO_UPLOAD_BYTES) {
      setError("Video uploads must be 100 MB or smaller.");
      return;
    }
    if (sourceType === "url" && !videoUrl.trim()) {
      setError("Please enter an HTTPS video URL.");
      return;
    }
    if (!pitch.trim()) {
      setError("Please write a short summary of your idea.");
      return;
    }

    const formData = new FormData();
    formData.append(
      "video_url_or_file",
      sourceType === "file" ? videoFile : videoUrl.trim()
    );
    formData.append("pitch_transcript", pitch.trim());

    setSaving(true);
    try {
      await createVideoSubmission(formData);
      setPitch("");
      setVideoFile(null);
      setVideoUrl("");
      setMessage("Your pitch was evaluated and is awaiting admin review.");
      await loadSubmissions();
    } catch (err) {
      setError(err.message || "Unable to submit your video pitch.");
    } finally {
      setSaving(false);
    }
  }

  const isStageTwo = Number(currentStage) === 2;

  async function handleViewPrivateVideo(submissionId) {
    setError("");
    try {
      const blob = await getPrivateVideoBlob(submissionId);
      setPrivateVideo({
        submissionId,
        url: URL.createObjectURL(blob),
      });
    } catch (viewError) {
      setError(viewError.message || "Unable to open your private video.");
    }
  }

  return (
    <section className="video-submissions-page">
      <div className="video-page-heading">
        <div>
          <span className="eyebrow">BEARILLY STUDENT PORTAL</span>
          <h1>Stage 2 Video Pitch</h1>
          <p>
            Share a video and a written summary of your idea. An AI score is
            preliminary; an admin reviews every submission.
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

      {message && <div className="alert alert-success">{message}</div>}
      {error && <div className="alert alert-error">{error}</div>}

      {!isStageTwo ? (
        <div className="video-information">
          <h2>Stage 2 submissions are not open yet</h2>
          <p>
            Pass Stage 1 to advance before submitting a video pitch. You can
            still review your existing submissions below.
          </p>
        </div>
      ) : (
        <>
          <div className="video-information">
            <h2>AI evaluation and privacy</h2>
            <p>
              If Gemini is enabled, only your written pitch is sent to Google
              for evaluation; your video file, video link, name, and school
              details are not sent. Google&apos;s Gemini free tier may use
              submitted prompts to improve its products. Avoid including
              personal information in your pitch.
            </p>
          </div>

          <div className="video-form-card">
            <h2>Submit your idea</h2>
            <form onSubmit={handleCreate}>
              <label>
                Written pitch summary
                <textarea
                  required
                  rows="6"
                  value={pitch}
                  onChange={(event) => setPitch(event.target.value)}
                  placeholder="Explain your future ambition, the challenge you want to address, and your proposed solution."
                />
              </label>

              <div className="video-source-selector">
                <span>Video source</span>
                <div className="video-source-options">
                  <label>
                    <input
                      type="radio"
                      name="video-source"
                      checked={sourceType === "file"}
                      onChange={() => setSourceType("file")}
                    />
                    Upload a video
                  </label>
                  <label>
                    <input
                      type="radio"
                      name="video-source"
                      checked={sourceType === "url"}
                      onChange={() => setSourceType("url")}
                    />
                    Provide an HTTPS link
                  </label>
                </div>
              </div>

              {sourceType === "file" ? (
                <label>
                  Video file (MP4, MOV, WebM, or M4V; maximum 100 MB)
                  <input
                    type="file"
                    accept=".mp4,.mov,.webm,.m4v,video/mp4,video/quicktime,video/webm"
                    required
                    onChange={(event) =>
                      setVideoFile(event.target.files?.[0] || null)
                    }
                  />
                </label>
              ) : (
                <label>
                  HTTPS video URL
                  <input
                    type="url"
                    required
                    value={videoUrl}
                    onChange={(event) => setVideoUrl(event.target.value)}
                    placeholder="https://example.com/my-video"
                  />
                </label>
              )}

              <button
                type="submit"
                className="button button-primary button-large"
                disabled={saving}
              >
                {saving ? "Evaluating pitch..." : "Submit for evaluation"}
              </button>
            </form>
          </div>
        </>
      )}

      <div className="video-list-section">
        <div className="video-list-heading">
          <div>
            <h2>My video submissions</h2>
            <p>AI results and admin review updates appear here.</p>
          </div>
          <button
            type="button"
            className="button button-outline"
            onClick={loadSubmissions}
            disabled={loading}
          >
            Refresh
          </button>
        </div>

        {loading && <p>Loading your video submissions...</p>}
        {!loading && submissions.length === 0 && (
          <div className="video-empty-state">
            <h3>No video submissions yet</h3>
            <p>Your submitted pitches will appear here.</p>
          </div>
        )}

        <div className="video-submission-list">
          {submissions.map((submission) => {
            const isExternalUrl =
              submission.video_url_or_file?.startsWith("https://");
            return (
              <article className="video-submission-card" key={submission.id}>
                <div className="video-submission-header">
                  <div>
                    <span className="video-submission-id">
                      Submission #{submission.id}
                    </span>
                    <h3>Video pitch</h3>
                  </div>
                  <span
                    className={`video-status ${getStatusClass(
                      submission.review_status
                    )}`}
                  >
                    {submission.review_status}
                  </span>
                </div>

                {isExternalUrl ? (
                  <p>
                    <a
                      href={submission.video_url_or_file}
                      target="_blank"
                      rel="noreferrer"
                    >
                      Open submitted video
                    </a>
                  </p>
                ) : (
                  <button
                    type="button"
                    className="button button-outline"
                    onClick={() => void handleViewPrivateVideo(submission.id)}
                  >
                    View my private video
                  </button>
                )}

                <p>{submission.pitch_transcript}</p>
                {submission.ai_score !== null && (
                  <div className="video-assessment-panel">
                    <h4>AI evaluation (preliminary)</h4>
                    <p>
                      <strong>Score:</strong> {submission.ai_score}/100
                    </p>
                    <p>{submission.ai_feedback}</p>
                  </div>
                )}
                {submission.admin_score !== null && (
                  <div className="video-feedback-panel">
                    <h4>Admin result</h4>
                    <p>{submission.admin_score}/100</p>
                  </div>
                )}
              </article>
            );
          })}
        </div>
      </div>

      {privateVideo && (
        <div className="portal-modal-backdrop">
          <section className="portal-modal portal-video-modal" role="dialog" aria-modal="true">
            <div className="portal-modal-heading">
              <h2>My video #{privateVideo.submissionId}</h2>
              <button
                type="button"
                className="button button-outline"
                onClick={() => setPrivateVideo(null)}
              >
                Close
              </button>
            </div>
            <video controls src={privateVideo.url}>
              Your browser does not support video playback.
            </video>
          </section>
        </div>
      )}
    </section>
  );
}
