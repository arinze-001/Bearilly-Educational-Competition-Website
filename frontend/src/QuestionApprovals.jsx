
import { useEffect, useState } from "react";
import {
  getTeacherQuestionSubmissions,
  reviewTeacherQuestionSubmission,
} from "./api/client";

import "./QuestionApprovals.css";

function getList(data) {
  return Array.isArray(data) ? data : data?.results || [];
}

export default function QuestionApprovals() {
  const [submissions, setSubmissions] = useState([]);
  const [feedback, setFeedback] = useState({});
  const [loading, setLoading] = useState(true);
  const [processingId, setProcessingId] = useState(null);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  async function loadSubmissions() {
    setLoading(true);
    setError("");

    try {
      const data = await getTeacherQuestionSubmissions();
      setSubmissions(getList(data));
    } catch (err) {
      setError(err.message || "Unable to load question submissions.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadSubmissions();
  }, []);

  async function handleReview(submission, decision) {
    setMessage("");
    setError("");

    const note = (feedback[submission.id] || "").trim();

    if (decision === "REJECT" && !note) {
      setError("Enter feedback before rejecting this question.");
      return;
    }

    const confirmed = window.confirm(
      decision === "APPROVE"
        ? "Approve this question and add it to the official examination question bank?"
        : "Reject this question and send the feedback to the teacher?"
    );

    if (!confirmed) return;

    setProcessingId(submission.id);

    try {
      await reviewTeacherQuestionSubmission(
        submission.id,
        decision,
        note
      );

      setMessage(
        decision === "APPROVE"
          ? "Question approved and added to the examination question bank."
          : "Question rejected. Feedback has been recorded."
      );

      await loadSubmissions();
    } catch (err) {
      setError(err.message || "The review could not be completed.");
    } finally {
      setProcessingId(null);
    }
  }

  const pending = submissions.filter(
    (item) => item.status === "PENDING_REVIEW"
  );

  return (
    <section className="question-approvals">
      <div className="question-approvals-heading">
        <div>
          <span className="eyebrow">ACADEMIC QUALITY CONTROL</span>
          <h2>Question Approvals</h2>
          <p>
            Review questions submitted by assigned teachers before
            adding them to the official examination question bank.
          </p>
        </div>

        <button
          className="button button-outline"
          onClick={loadSubmissions}
          disabled={loading}
        >
          Refresh
        </button>
      </div>

      <div className="question-approval-stat">
        <span>Awaiting Review</span>
        <strong>{pending.length}</strong>
      </div>

      {message && <div className="alert alert-success">{message}</div>}
      {error && <div className="alert alert-error">{error}</div>}

      {loading ? (
        <p>Loading submitted questions...</p>
      ) : pending.length === 0 ? (
        <div className="empty-state">
          <h3>No questions awaiting approval</h3>
          <p>New teacher submissions will appear here.</p>
        </div>
      ) : (
        <div className="question-approval-list">
          {pending.map((submission) => (
            <article
              className="question-approval-card"
              key={submission.id}
            >
              <div className="question-approval-meta">
                <span>Teacher: {submission.teacher_name}</span>
                <span>
                  Examination: {submission.examination_title}
                </span>
                <span>Difficulty: {submission.difficulty}</span>
                <span>Marks: {submission.marks}</span>
              </div>

              <h3>{submission.question_text}</h3>

              {submission.explanation && (
                <p className="question-explanation">
                  <strong>Explanation:</strong>{" "}
                  {submission.explanation}
                </p>
              )}

              <h4>Submitted Answer Options</h4>

              <div className="question-option-list">
                {(submission.options || []).map((option) => (
                  <div
                    className={`question-option ${
                      option.is_correct ? "correct" : ""
                    }`}
                    key={option.id || option.option_label}
                  >
                    <strong>{option.option_label}.</strong>
                    <span>{option.option_text}</span>
                    {option.is_correct && (
                      <span className="correct-answer">
                        Correct answer
                      </span>
                    )}
                  </div>
                ))}
              </div>

              <label className="question-feedback-label">
                Review feedback
                <textarea
                  rows="3"
                  value={feedback[submission.id] || ""}
                  onChange={(event) =>
                    setFeedback((previous) => ({
                      ...previous,
                      [submission.id]: event.target.value,
                    }))
                  }
                  placeholder="Enter feedback for the teacher. Required when rejecting."
                />
              </label>

              <div className="question-review-actions">
                <button
                  className="button button-primary"
                  disabled={processingId !== null}
                  onClick={() =>
                    handleReview(submission, "APPROVE")
                  }
                >
                  {processingId === submission.id
                    ? "Processing..."
                    : "Approve Question"}
                </button>

                <button
                  className="button button-outline"
                  disabled={processingId !== null}
                  onClick={() =>
                    handleReview(submission, "REJECT")
                  }
                >
                  Reject Question
                </button>
              </div>
            </article>
          ))}
        </div>
      )}
    </section>
  );
}
