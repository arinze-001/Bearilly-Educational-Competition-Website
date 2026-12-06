import { useCallback, useEffect, useRef, useState } from "react";
import {
  getExaminationAttempts,
  getExaminations,
  submitExamination,
} from "./api.js";

function getList(data) {
  return Array.isArray(data) ? data : data?.results || [];
}

function formatTime(seconds) {
  const minutes = Math.floor(seconds / 60);
  const remaining = seconds % 60;
  return `${String(minutes).padStart(2, "0")}:${String(remaining).padStart(2, "0")}`;
}

export default function Examinations({ onBack, onStageAdvanced }) {
  const [examinations, setExaminations] = useState([]);
  const [attempts, setAttempts] = useState([]);
  const [activeExam, setActiveExam] = useState(null);
  const [answers, setAnswers] = useState({});
  const [questionIndex, setQuestionIndex] = useState(0);
  const [remainingSeconds, setRemainingSeconds] = useState(0);
  const [result, setResult] = useState(null);
  const [confirmSubmit, setConfirmSubmit] = useState(false);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const submittedRef = useRef(false);
  const timeoutTriggeredRef = useRef(false);

  const loadExaminations = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const [examData, attemptData] = await Promise.all([
        getExaminations(),
        getExaminationAttempts(),
      ]);
      setExaminations(getList(examData));
      setAttempts(getList(attemptData));
    } catch (loadError) {
      setError(loadError.message || "Unable to load examinations.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    let active = true;
    Promise.all([getExaminations(), getExaminationAttempts()])
      .then(([examData, attemptData]) => {
        if (!active) return;
        setExaminations(getList(examData));
        setAttempts(getList(attemptData));
      })
      .catch((loadError) => {
        if (active) {
          setError(loadError.message || "Unable to load examinations.");
        }
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, []);

  const handleSubmit = useCallback(
    async (timedOut = false) => {
      if (!activeExam || submitting || submittedRef.current) return;
      submittedRef.current = true;
      setSubmitting(true);
      setError("");
      setMessage(timedOut ? "Time is up. Your answers are being submitted." : "");

      try {
        const submitted = await submitExamination(
          activeExam.id,
          Object.entries(answers).map(([questionId, selectedOption]) => ({
            question_id: Number(questionId),
            selected_option: selectedOption,
          }))
        );
        setResult(submitted);
        setAttempts((current) => [...current, submitted]);
        if (submitted.passed) onStageAdvanced?.();
      } catch (submitError) {
        submittedRef.current = false;
        setMessage("");
        setError(submitError.message || "Unable to submit your examination.");
      } finally {
        setSubmitting(false);
        setConfirmSubmit(false);
      }
    },
    [activeExam, answers, onStageAdvanced, submitting]
  );

  useEffect(() => {
    if (
      !activeExam ||
      !activeExam.questions.length ||
      result ||
      submitting ||
      remainingSeconds > 0 ||
      timeoutTriggeredRef.current
    ) {
      return undefined;
    }
    timeoutTriggeredRef.current = true;
    void handleSubmit(true);
    return undefined;
  }, [activeExam, handleSubmit, remainingSeconds, result, submitting]);

  useEffect(() => {
    if (!activeExam || result || submitting || remainingSeconds <= 0) {
      return undefined;
    }
    const timerId = window.setInterval(
      () => setRemainingSeconds((seconds) => Math.max(0, seconds - 1)),
      1000
    );
    return () => window.clearInterval(timerId);
  }, [activeExam, remainingSeconds, result, submitting]);

  const attemptsByExam = new Map(
    attempts.map((attempt) => [Number(attempt.exam), attempt])
  );
  const questions = activeExam?.questions || [];
  const currentQuestion = questions[questionIndex];
  const answeredCount = Object.keys(answers).length;
  const progress = questions.length
    ? Math.round((answeredCount / questions.length) * 100)
    : 0;

  function startExam(exam) {
    setActiveExam(exam);
    setAnswers({});
    setQuestionIndex(0);
    setRemainingSeconds(Number(exam.duration_minutes) * 60);
    setResult(null);
    setError("");
    setMessage("");
    submittedRef.current = false;
    timeoutTriggeredRef.current = false;
  }

  function returnToExamList() {
    setActiveExam(null);
    setAnswers({});
    setResult(null);
    setConfirmSubmit(false);
    setError("");
    setMessage("");
  }

  return (
    <section className="portal-page">
      <button
        type="button"
        className="button button-outline"
        onClick={onBack}
        disabled={Boolean(activeExam && !result)}
      >
        Back to dashboard
      </button>

      <div className="portal-page-heading">
        <div>
          <span className="eyebrow">STAGE 1</span>
          <h1>{activeExam ? activeExam.subject : "Examinations"}</h1>
          <p>
            {activeExam
              ? "Choose one answer for each question. You can change answers before submitting."
              : "You can attempt each exam once. A score of 60% or higher passes."}
          </p>
        </div>
        {activeExam && !result && (
          <div
            className={`portal-timer ${remainingSeconds < 60 ? "urgent" : ""}`}
            aria-live="polite"
          >
            <span>Time left</span>
            <strong>{formatTime(remainingSeconds)}</strong>
          </div>
        )}
      </div>

      {error && <div className="alert alert-error">{error}</div>}
      {message && <div className="alert alert-success">{message}</div>}

      {loading ? (
        <p>Loading examinations…</p>
      ) : result ? (
        <article className="portal-card exam-result">
          <span className="eyebrow">EXAM COMPLETE</span>
          <h2>{result.passed ? "Great work — you passed!" : "Exam submitted"}</h2>
          <p className="exam-score">{result.score}%</p>
          <p>
            {result.passed
              ? "You have advanced to Stage 2. Your prizes and notifications are on your dashboard."
              : "Your score has been saved. You can review it on your dashboard."}
          </p>
          <button
            type="button"
            className="button button-primary"
            onClick={returnToExamList}
          >
            Return to exams
          </button>
        </article>
      ) : activeExam ? (
        <div className="exam-layout">
          <aside className="portal-card exam-navigator">
            <div className="exam-progress-heading">
              <strong>Progress</strong>
              <span>{answeredCount}/{questions.length} answered</span>
            </div>
            <div
              className="portal-progress"
              role="progressbar"
              aria-valuenow={progress}
              aria-valuemin="0"
              aria-valuemax="100"
            >
              <span style={{ width: `${progress}%` }} />
            </div>
            <p className="portal-muted">Tap a number to visit that question.</p>
            <div className="question-number-grid">
              {questions.map((question, index) => (
                <button
                  type="button"
                  key={question.id}
                  className={[
                    index === questionIndex ? "current" : "",
                    answers[question.id] ? "answered" : "",
                  ]
                    .filter(Boolean)
                    .join(" ")}
                  aria-label={`Question ${index + 1}${answers[question.id] ? ", answered" : ", unanswered"}`}
                  aria-current={index === questionIndex ? "step" : undefined}
                  onClick={() => setQuestionIndex(index)}
                >
                  {index + 1}
                </button>
              ))}
            </div>
          </aside>

          <div className="exam-main">
            {currentQuestion ? (
              <article className="portal-card exam-question">
                <span className="eyebrow">
                  QUESTION {questionIndex + 1} OF {questions.length}
                </span>
                <h2>{currentQuestion.question_text}</h2>
                <div className="exam-answer-options">
                  {["A", "B", "C", "D"].map((letter) => {
                    const option = currentQuestion[`option_${letter.toLowerCase()}`];
                    return (
                      <button
                        type="button"
                        key={letter}
                        className={
                          answers[currentQuestion.id] === letter
                            ? "selected"
                            : ""
                        }
                        onClick={() =>
                          setAnswers((current) => ({
                            ...current,
                            [currentQuestion.id]: letter,
                          }))
                        }
                      >
                        <strong>{letter}</strong>
                        <span>{option}</span>
                      </button>
                    );
                  })}
                </div>
                <div className="exam-question-actions">
                  <button
                    type="button"
                    className="button button-outline"
                    onClick={() => setQuestionIndex((index) => index - 1)}
                    disabled={questionIndex === 0}
                  >
                    Previous
                  </button>
                  {questionIndex < questions.length - 1 ? (
                    <button
                      type="button"
                      className="button button-primary"
                      onClick={() => setQuestionIndex((index) => index + 1)}
                    >
                      Next question
                    </button>
                  ) : (
                    <button
                      type="button"
                      className="button button-gold"
                      onClick={() => setConfirmSubmit(true)}
                      disabled={submitting}
                    >
                      Review and submit
                    </button>
                  )}
                </div>
              </article>
            ) : (
              <article className="portal-card">
                <h2>This exam has no questions yet</h2>
                <p>Please ask an administrator to add questions.</p>
              </article>
            )}
          </div>
        </div>
      ) : examinations.length === 0 ? (
        <div className="portal-card portal-empty">
          <h2>No examinations are available yet</h2>
          <p>Check again later or ask your competition administrator.</p>
          <button
            type="button"
            className="button button-outline"
            onClick={() => void loadExaminations()}
          >
            Refresh
          </button>
        </div>
      ) : (
        <div className="portal-card-grid">
          {examinations.map((exam) => {
            const attempt = attemptsByExam.get(Number(exam.id));
            return (
              <article className="portal-card exam-list-card" key={exam.id}>
                <span className={`portal-status ${attempt ? "complete" : ""}`}>
                  {attempt ? "Completed" : "Ready"}
                </span>
                <h2>{exam.subject}</h2>
                <p>{exam.academic_category}</p>
                <p>
                  {exam.questions.length} questions · {exam.duration_minutes} minutes
                </p>
                {attempt && (
                  <p>
                    Your result: <strong>{attempt.score}%</strong> —{" "}
                    {attempt.passed ? "Passed" : "Not passed"}
                  </p>
                )}
                <button
                  type="button"
                  className="button button-primary full-width"
                  disabled={Boolean(attempt)}
                  onClick={() => startExam(exam)}
                >
                  {attempt ? "Already attempted" : "Start exam"}
                </button>
              </article>
            );
          })}
        </div>
      )}

      {confirmSubmit && (
        <div
          className="portal-modal-backdrop"
          role="presentation"
          onMouseDown={(event) => {
            if (event.target === event.currentTarget) setConfirmSubmit(false);
          }}
        >
          <section
            className="portal-modal"
            role="dialog"
            aria-modal="true"
            aria-labelledby="exam-confirm-title"
          >
            <h2 id="exam-confirm-title">Submit your exam?</h2>
            <p>
              You answered {answeredCount} of {questions.length} questions.
              Unanswered questions count as incorrect, and you cannot try again.
            </p>
            <div className="portal-modal-actions">
              <button
                type="button"
                className="button button-outline"
                onClick={() => setConfirmSubmit(false)}
              >
                Keep checking
              </button>
              <button
                type="button"
                className="button button-primary"
                onClick={() => void handleSubmit(false)}
                disabled={submitting}
              >
                {submitting ? "Submitting…" : "Submit exam"}
              </button>
            </div>
          </section>
        </div>
      )}
    </section>
  );
}
