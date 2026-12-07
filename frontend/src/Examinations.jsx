
import { useEffect, useRef, useState } from "react";
import {
  getAccessToken,
  getExaminations,
  startExamination,
  getExaminationAttempt,
  saveExaminationAnswer,
  submitExamination,
} from "./api/client";

const ATTEMPT_STORAGE_KEY = "bearilly_active_examination_attempt";

function getList(data) {
  return Array.isArray(data) ? data : data?.results || [];
}

function formatTime(seconds) {
  const safeSeconds = Math.max(0, seconds || 0);
  const minutes = Math.floor(safeSeconds / 60);
  const remaining = safeSeconds % 60;

  return `${String(minutes).padStart(2, "0")}:${String(remaining).padStart(2, "0")}`;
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

function restoreAnswers(attempt) {
  const restored = {};

  for (const question of attempt?.questions || []) {
    if (
      question.selected_option !== null &&
      question.selected_option !== undefined
    ) {
      restored[question.id] = question.selected_option;
    }
  }

  return restored;
}

function isSubmitted(attempt) {
  return Boolean(attempt?.submitted_at) ||
    ["SUBMITTED", "COMPLETED", "AUTO_SUBMITTED", "GRADED"].includes(
      attempt?.status
    );
}

export default function Examinations({ onBack, onStageAdvanced }) {
  const [examinations, setExaminations] = useState([]);
  const [activeAttempt, setActiveAttempt] = useState(null);
  const [currentQuestionIndex, setCurrentQuestionIndex] = useState(0);
  const [answers, setAnswers] = useState({});
  const [remainingSeconds, setRemainingSeconds] = useState(null);

  const [loading, setLoading] = useState(true);
  const [starting, setStarting] = useState(false);
  const [savingQuestion, setSavingQuestion] = useState(null);
  const [submitting, setSubmitting] = useState(false);

  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  const submittingRef = useRef(false);
  const answerSavePromises = useRef(new Map());

  function activateAttempt(attempt) {
    setActiveAttempt(attempt);
    setAnswers(restoreAnswers(attempt));
    setCurrentQuestionIndex(0);
    setRemainingSeconds(null);
    submittingRef.current = false;

    if (attempt?.id) {
      sessionStorage.setItem(
        ATTEMPT_STORAGE_KEY,
        String(attempt.id)
      );
    }
  }

  async function loadExaminations() {
    setLoading(true);
    setError("");

    try {
      if (!getAccessToken()) {
        throw new Error("Please log in to access examinations.");
      }

      const data = await getExaminations();
      setExaminations(getList(data));
    } catch (err) {
      setError(err.message || "Unable to load examinations.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    let cancelled = false;

    async function initialize() {
      setLoading(true);

      try {
        if (!getAccessToken()) {
          throw new Error("Please log in to access examinations.");
        }

        const savedAttemptId = sessionStorage.getItem(
          ATTEMPT_STORAGE_KEY
        );

        if (savedAttemptId) {
          try {
            const attempt = await getExaminationAttempt(savedAttemptId);

            if (!cancelled) {
              activateAttempt(attempt);
              setMessage(
                isSubmitted(attempt)
                  ? "Your previously submitted examination has been restored."
                  : "Your active examination has been restored."
              );
            }

            return;
          } catch {
            sessionStorage.removeItem(ATTEMPT_STORAGE_KEY);
          }
        }

        const data = await getExaminations();

        if (!cancelled) {
          setExaminations(getList(data));
        }
      } catch (err) {
        if (!cancelled) {
          setError(err.message || "Unable to load examinations.");
        }
      } finally {
        if (!cancelled) {
          setLoading(false);
        }
      }
    }

    initialize();

    return () => {
      cancelled = true;
    };
  }, []);

  const questions = [...(activeAttempt?.questions || [])].sort(
    (a, b) => a.display_order - b.display_order
  );

  const currentQuestion = questions[currentQuestionIndex];
  const submitted = isSubmitted(activeAttempt);

  useEffect(() => {
    if (!activeAttempt?.deadline_at || submitted) {
      setRemainingSeconds(null);
      return undefined;
    }

    function updateCountdown() {
      const deadline = new Date(activeAttempt.deadline_at).getTime();
      const remaining = Math.max(
        0,
        Math.ceil((deadline - Date.now()) / 1000)
      );

      setRemainingSeconds(remaining);
    }

    updateCountdown();

    const timer = window.setInterval(updateCountdown, 1000);

    return () => window.clearInterval(timer);
  }, [activeAttempt?.deadline_at, submitted]);

  useEffect(() => {
    if (
      remainingSeconds === 0 &&
      activeAttempt &&
      !submitted &&
      !submittingRef.current
    ) {
      void submitAttempt(true);
    }
  }, [remainingSeconds, activeAttempt, submitted]);

  async function handleStartExamination(examination) {
    setStarting(true);
    setError("");
    setMessage("");

    try {
      const attempt = await startExamination(examination.id);

      activateAttempt(attempt);

      setMessage(
        isSubmitted(attempt)
          ? "This examination has already been submitted."
          : "Your examination has started. Your answers are saved as you work."
      );
    } catch (err) {
      setError(
        err.message ||
          "Unable to start this examination. Check your registration and profile approval."
      );
    } finally {
      setStarting(false);
    }
  }

  async function handleAnswerSelection(question, option) {
    if (!activeAttempt || submitted || submitting) return;
    if (savingQuestion === question.id) return;

    const questionId = question.id;
    const optionId = option.id;
    const previousAnswer = answers[questionId];

    setAnswers((previous) => ({
      ...previous,
      [questionId]: optionId,
    }));

    setSavingQuestion(questionId);
    setError("");

    const savePromise = saveExaminationAnswer(questionId, optionId);
    answerSavePromises.current.set(questionId, savePromise);

    try {
      await savePromise;
    } catch (err) {
      setError(
        `Your answer could not be saved: ${err.message}. Please select the option again.`
      );

      setAnswers((previous) => {
        const updated = { ...previous };

        if (previousAnswer === undefined) {
          delete updated[questionId];
        } else {
          updated[questionId] = previousAnswer;
        }

        return updated;
      });
    } finally {
      if (answerSavePromises.current.get(questionId) === savePromise) {
        answerSavePromises.current.delete(questionId);
      }

      setSavingQuestion(null);
    }
  }

  async function submitAttempt(autoSubmit = false) {
    if (!activeAttempt || submittingRef.current || submitted) return;

    if (
      !autoSubmit &&
      !window.confirm(
        "Are you sure you want to submit your examination? You cannot continue after submission."
      )
    ) {
      return;
    }

    submittingRef.current = true;
    setSubmitting(true);
    setError("");
    setMessage("");

    try {
      await Promise.all(answerSavePromises.current.values());

      const result = await submitExamination(activeAttempt.id);

      setActiveAttempt(result);
      setAnswers(restoreAnswers(result));

      sessionStorage.setItem(
        ATTEMPT_STORAGE_KEY,
        String(result.id)
      );

      setMessage(
        autoSubmit
          ? "Time has ended. Your examination was submitted automatically."
          : "Your examination has been submitted successfully."
      );

      if (result.is_passed === true) {
        onStageAdvanced?.();
      }
    } catch (err) {
      submittingRef.current = false;
      setError(err.message || "Unable to submit your examination.");
    } finally {
      setSubmitting(false);
    }
  }

  async function handleReturnToExaminations() {
    setActiveAttempt(null);
    setAnswers({});
    setCurrentQuestionIndex(0);
    setRemainingSeconds(null);
    setMessage("");
    setError("");
    submittingRef.current = false;

    sessionStorage.removeItem(ATTEMPT_STORAGE_KEY);

    await loadExaminations();
  }

  if (loading) {
    return (
      <section className="dashboard-page">
        <p className="loading-text">Loading examinations...</p>
      </section>
    );
  }

  return (
    <section className="dashboard-page examination-page">
      <button
        type="button"
        className="button button-outline"
        onClick={onBack}
        disabled={Boolean(activeAttempt && !submitted)}
      >
        Back to Dashboard
      </button>

      <div className="dashboard-heading examination-heading">
        <div>
          <span className="eyebrow">BEARILLY STUDENT PORTAL</span>
          <h1>
            {activeAttempt ? "Examination Workspace" : "Examinations"}
          </h1>
          <p>
            {activeAttempt
              ? "Complete your examination and submit your answers."
              : "View and access your available examinations."}
          </p>
        </div>
      </div>

      {message && <div className="alert alert-success">{message}</div>}
      {error && <div className="alert alert-error">{error}</div>}

      {!activeAttempt && (
        <>
          <div className="profile-information">
            <strong>Before you begin</strong>
            <p>
              Access requires an approved student profile and approved
              competition registration. Submit before your timer expires.
            </p>
          </div>

          {examinations.length === 0 ? (
            <div className="empty-state">
              <div className="feature-icon">📝</div>
              <h2>No examinations available</h2>
              <p>
                Published examinations will appear here when available.
              </p>
              <button
                type="button"
                className="button button-outline"
                onClick={loadExaminations}
              >
                Refresh Examinations
              </button>
            </div>
          ) : (
            <div className="examination-grid">
              {examinations.map((examination) => (
                <article className="examination-card" key={examination.id}>
                  <span className="status-pill">
                    {examination.is_published ? "Published" : "Unavailable"}
                  </span>

                  <h2>{examination.title}</h2>
                  <p>
                    {examination.description || "Examination information."}
                  </p>

                  <div className="examination-information">
                    <p>
                      <strong>Competition:</strong>{" "}
                      {examination.competition_name}
                    </p>
                    <p>
                      <strong>Category:</strong> {examination.category_name}
                    </p>
                    <p>
                      <strong>Questions:</strong> {examination.total_questions}
                    </p>
                    <p>
                      <strong>Duration:</strong>{" "}
                      {examination.duration_minutes} minutes
                    </p>
                  </div>

                  <button
                    type="button"
                    className="button button-primary button-large full-width"
                    disabled={starting || !examination.is_published}
                    onClick={() => handleStartExamination(examination)}
                  >
                    {starting ? "Starting Examination..." : "Start Examination"}
                  </button>
                </article>
              ))}
            </div>
          )}
        </>
      )}

      {activeAttempt && !submitted && (
        <>
          <div className="exam-timer-card">
            <div>
              <span className="eyebrow">TIME REMAINING</span>
              <h2>{formatTime(remainingSeconds)}</h2>
            </div>
            <div>
              <strong>{activeAttempt.examination_title}</strong>
              <p>Deadline: {formatDate(activeAttempt.deadline_at)}</p>
            </div>
          </div>

          <div className="exam-progress">
            <div className="exam-progress-heading">
              <strong>Examination Progress</strong>
              <span>
                {questions.length
                  ? `${currentQuestionIndex + 1} of ${questions.length}`
                  : "No questions"}
              </span>
            </div>

            <div className="exam-progress-track">
              <div
                className="exam-progress-fill"
                style={{
                  width: `${
                    questions.length
                      ? ((currentQuestionIndex + 1) / questions.length) * 100
                      : 0
                  }%`,
                }}
              />
            </div>
          </div>

          {questions.length === 0 ? (
            <div className="empty-state">
              <h2>No questions were returned</h2>
              <p>Please contact the examination administrator.</p>
            </div>
          ) : (
            <div className="exam-workspace">
              <div className="question-navigation">
                <h3>Question Navigation</h3>

                <div className="question-number-grid">
                  {questions.map((question, index) => (
                    <button
                      type="button"
                      key={question.id}
                      className={[
                        "question-number",
                        index === currentQuestionIndex ? "active" : "",
                        answers[question.id] !== undefined ? "answered" : "",
                      ]
                        .filter(Boolean)
                        .join(" ")}
                      onClick={() => setCurrentQuestionIndex(index)}
                    >
                      {index + 1}
                    </button>
                  ))}
                </div>

                <p className="question-legend">
                  <span className="legend-answered"></span> Answered
                </p>
                <p className="question-legend">
                  <span className="legend-current"></span> Current question
                </p>
              </div>

              {currentQuestion && (
                <article className="question-card">
                  <div className="question-card-heading">
                    <span className="eyebrow">
                      QUESTION {currentQuestionIndex + 1}
                    </span>
                    <span className="question-marks">
                      {currentQuestion.marks} marks
                    </span>
                  </div>

                  <h2>{currentQuestion.question_text}</h2>

                  <div className="answer-options">
                    {(currentQuestion.options || []).map((option) => {
                      const selected =
                        Number(answers[currentQuestion.id]) ===
                        Number(option.id);

                      return (
                        <button
                          type="button"
                          key={option.id}
                          className={[
                            "answer-option",
                            selected ? "selected" : "",
                          ]
                            .filter(Boolean)
                            .join(" ")}
                          disabled={
                            savingQuestion === currentQuestion.id ||
                            submitting
                          }
                          onClick={() =>
                            handleAnswerSelection(currentQuestion, option)
                          }
                        >
                          <span className="answer-option-label">
                            {option.option_label}
                          </span>
                          <span>{option.option_text}</span>
                          {selected && (
                            <span className="answer-selected-mark">✓</span>
                          )}
                        </button>
                      );
                    })}
                  </div>

                  <div className="answer-save-status">
                    {savingQuestion === currentQuestion.id
                      ? "Saving your answer..."
                      : answers[currentQuestion.id] !== undefined
                        ? "Answer saved"
                        : "Choose an answer"}
                  </div>

                  <div className="question-actions">
                    <button
                      type="button"
                      className="button button-outline"
                      disabled={
                        currentQuestionIndex === 0 || submitting
                      }
                      onClick={() =>
                        setCurrentQuestionIndex((index) => index - 1)
                      }
                    >
                      Previous
                    </button>

                    {currentQuestionIndex < questions.length - 1 ? (
                      <button
                        type="button"
                        className="button button-primary"
                        disabled={submitting}
                        onClick={() =>
                          setCurrentQuestionIndex((index) => index + 1)
                        }
                      >
                        Next Question
                      </button>
                    ) : (
                      <button
                        type="button"
                        className="button button-primary"
                        onClick={() => submitAttempt(false)}
                        disabled={submitting || savingQuestion !== null}
                      >
                        {submitting ? "Submitting..." : "Submit Examination"}
                      </button>
                    )}
                  </div>
                </article>
              )}
            </div>
          )}

          <div className="exam-submit-section">
            <p>
              Make sure your answers are saved before submitting. You cannot
              continue after submission.
            </p>

            <button
              type="button"
              className="button button-gold button-large"
              disabled={submitting || savingQuestion !== null}
              onClick={() => submitAttempt(false)}
            >
              {submitting
                ? "Submitting Examination..."
                : "Finish and Submit Examination"}
            </button>
          </div>
        </>
      )}

      {activeAttempt && submitted && (
        <div className="exam-result-card">
          <span className="eyebrow">EXAMINATION COMPLETED</span>
          <h2>Your examination has been submitted.</h2>

          <p>
            <strong>Examination:</strong> {activeAttempt.examination_title}
          </p>
          <p>
            <strong>Status:</strong> {activeAttempt.status}
          </p>
          <p>
            <strong>Submitted:</strong> {formatDate(activeAttempt.submitted_at)}
          </p>

          {activeAttempt.marks_obtained != null && (
            <p>
              <strong>Marks Obtained:</strong> {activeAttempt.marks_obtained}
            </p>
          )}

          {activeAttempt.total_marks != null && (
            <p>
              <strong>Total Marks:</strong> {activeAttempt.total_marks}
            </p>
          )}

          {activeAttempt.percentage != null && (
            <p>
              <strong>Percentage:</strong> {activeAttempt.percentage}%
            </p>
          )}

          {activeAttempt.is_passed != null && (
            <p>
              <strong>Outcome:</strong>{" "}
              {activeAttempt.is_passed ? "Passed" : "Not Passed"}
            </p>
          )}

          <p className="exam-result-note">
            Results and answer review are subject to the examination's
            configured release policy.
          </p>

          <button
            type="button"
            className="button button-primary button-large"
            onClick={handleReturnToExaminations}
          >
            Return to Examinations
          </button>
        </div>
      )}
    </section>
  );
}
