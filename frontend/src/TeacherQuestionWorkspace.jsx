
import { useEffect, useState } from "react";
import {
  getTeacherQuestionSubmissions,
  createTeacherQuestionSubmission,
  updateTeacherQuestionSubmission,
  submitTeacherQuestionSubmission,
} from "./api/client";
import "./TeacherQuestionWorkspace.css";

const emptyForm = {
  examination: "",
  question_text: "",
  explanation: "",
  difficulty: "MEDIUM",
  marks: 1,
  options: [
    { option_label: "A", option_text: "", is_correct: true },
    { option_label: "B", option_text: "", is_correct: false },
    { option_label: "C", option_text: "", is_correct: false },
    { option_label: "D", option_text: "", is_correct: false },
  ],
};

const labels = ["A", "B", "C", "D", "E"];

function getList(data) {
  return Array.isArray(data) ? data : data?.results || [];
}

function getErrorMessage(error) {
  const data = error?.response?.data || error?.data;

  if (data && typeof data === "object") {
    return Object.entries(data)
      .map(([key, value]) => {
        const message = Array.isArray(value)
          ? value.join(" ")
          : typeof value === "string"
            ? value
            : JSON.stringify(value);

        return `${key}: ${message}`;
      })
      .join("\n");
  }

  return error?.message || "Something went wrong.";
}

export default function TeacherQuestionWorkspace({
  examinationAssignments = [],
}) {
  const [submissions, setSubmissions] = useState([]);
  const [form, setForm] = useState(emptyForm);
  const [editingId, setEditingId] = useState(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [showForm, setShowForm] = useState(false);

  const examinations = examinationAssignments
    .map((item) => ({
      id: item.examination,
      title: item.examination_title || `Examination ${item.examination}`,
    }))
    .filter((item) => item.id);

  async function loadSubmissions() {
    setLoading(true);
    setError("");

    try {
      const data = await getTeacherQuestionSubmissions();
      setSubmissions(getList(data));
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadSubmissions();
  }, []);

  function updateField(field, value) {
    setForm((current) => ({
      ...current,
      [field]: value,
    }));
  }

  function updateOption(index, field, value) {
    setForm((current) => ({
      ...current,
      options: current.options.map((option, optionIndex) => ({
        ...option,
        [field]: optionIndex === index ? value : option[field],
        ...(field === "is_correct" && value
          ? { is_correct: optionIndex === index }
          : {}),
      })),
    }));
  }

  function addOption() {
    if (form.options.length >= 5) return;

    const nextIndex = form.options.length;

    setForm((current) => ({
      ...current,
      options: [
        ...current.options,
        {
          option_label: labels[nextIndex],
          option_text: "",
          is_correct: false,
        },
      ],
    }));
  }

  function removeOption(index) {
    if (form.options.length <= 2) return;

    setForm((current) => {
      const options = current.options.filter(
        (_, optionIndex) => optionIndex !== index
      );

      return {
        ...current,
        options: options.map((option, optionIndex) => ({
          ...option,
          option_label: labels[optionIndex],
        })),
      };
    });
  }

  function startNewQuestion() {
    setEditingId(null);
    setForm({
      ...emptyForm,
      examination: examinations[0]
        ? String(examinations[0].id)
        : "",
    });
    setError("");
    setMessage("");
    setShowForm(true);
  }

  function editQuestion(submission) {
    setEditingId(submission.id);
    setForm({
      examination: String(submission.examination),
      question_text: submission.question_text || "",
      explanation: submission.explanation || "",
      difficulty: submission.difficulty || "MEDIUM",
      marks: submission.marks || 1,
      options: (submission.options || []).map((option, index) => ({
        option_label: option.option_label || labels[index],
        option_text: option.option_text || "",
        is_correct: Boolean(option.is_correct),
      })),
    });
    setError("");
    setMessage("");
    setShowForm(true);
  }

  function validateForm() {
    if (!form.examination) {
      return "Select an assigned examination.";
    }

    if (!form.question_text.trim()) {
      return "Enter the question.";
    }

    if (form.options.length < 2 || form.options.length > 5) {
      return "Provide between 2 and 5 answer options.";
    }

    if (form.options.some((option) => !option.option_text.trim())) {
      return "Complete every answer option.";
    }

    if (form.options.filter((option) => option.is_correct).length !== 1) {
      return "Select exactly one correct answer.";
    }

    if (!Number.isInteger(Number(form.marks)) || Number(form.marks) < 1) {
      return "Marks must be a positive whole number.";
    }

    return "";
  }

  async function saveQuestion(submit = false) {
    const validationError = validateForm();

    if (validationError) {
      setError(validationError);
      return;
    }

    const payload = {
      examination: Number(form.examination),
      question_text: form.question_text.trim(),
      explanation: form.explanation.trim(),
      difficulty: form.difficulty,
      marks: Number(form.marks),
      options: form.options.map((option, index) => ({
        option_label: labels[index],
        option_text: option.option_text.trim(),
        is_correct: option.is_correct,
      })),
    };

    setSaving(true);
    setError("");
    setMessage("");

    try {
      let result;

      if (editingId) {
        result = await updateTeacherQuestionSubmission(
          editingId,
          payload
        );
      } else {
        result = await createTeacherQuestionSubmission(payload);
      }

      if (submit) {
        await submitTeacherQuestionSubmission(result.id);
      }

      setMessage(
        submit
          ? "Question submitted successfully for administrator review."
          : "Question draft saved successfully."
      );

      setShowForm(false);
      setEditingId(null);
      setForm(emptyForm);

      await loadSubmissions();
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setSaving(false);
    }
  }

  function statusClass(status) {
    return `question-status status-${String(status || "DRAFT").toLowerCase()}`;
  }

  return (
    <section className="teacher-question-workspace">
      <div className="question-workspace-heading">
        <div>
          <span className="eyebrow">TEACHER QUESTION BANK</span>
          <h2>Question Setting Workspace</h2>
          <p>
            Create examination questions and submit them for
            administrator approval.
          </p>
        </div>

        <button
          className="button button-primary"
          onClick={startNewQuestion}
          disabled={examinations.length === 0}
        >
          + Create Question
        </button>
      </div>

      {error && (
        <div className="question-alert question-alert-error">
          {error}
        </div>
      )}

      {message && (
        <div className="question-alert question-alert-success">
          {message}
        </div>
      )}

      {examinations.length === 0 && (
        <div className="question-empty">
          <h3>No examination assignments</h3>
          <p>
            An administrator must assign you to an examination
            before you can create questions.
          </p>
        </div>
      )}

      {showForm && (
        <div className="question-editor">
          <div className="question-editor-heading">
            <h3>{editingId ? "Edit Question" : "Create New Question"}</h3>
            <button
              className="text-button"
              onClick={() => setShowForm(false)}
            >
              Close
            </button>
          </div>

          <label>Assigned Examination</label>
          <select
            value={form.examination}
            disabled={Boolean(editingId)}
            onChange={(event) =>
              updateField("examination", event.target.value)
            }
          >
            <option value="">Select examination</option>
            {examinations.map((exam) => (
              <option key={exam.id} value={exam.id}>
                {exam.title}
              </option>
            ))}
          </select>

          <label>Question</label>
          <textarea
            rows="4"
            value={form.question_text}
            onChange={(event) =>
              updateField("question_text", event.target.value)
            }
            placeholder="Write your examination question..."
          />

          <div className="question-form-grid">
            <div>
              <label>Difficulty</label>
              <select
                value={form.difficulty}
                onChange={(event) =>
                  updateField("difficulty", event.target.value)
                }
              >
                <option value="EASY">Easy</option>
                <option value="MEDIUM">Medium</option>
                <option value="HARD">Hard</option>
              </select>
            </div>

            <div>
              <label>Marks</label>
              <input
                type="number"
                min="1"
                step="1"
                value={form.marks}
                onChange={(event) =>
                  updateField("marks", event.target.value)
                }
              />
            </div>
          </div>

          <div className="question-options-heading">
            <div>
              <h4>Answer Options</h4>
              <p>Select the radio button beside the correct answer.</p>
            </div>

            <button
              type="button"
              className="button button-outline"
              onClick={addOption}
              disabled={form.options.length >= 5}
            >
              + Add Option
            </button>
          </div>

          {form.options.map((option, index) => (
            <div className="question-option-row" key={option.option_label}>
              <label className="correct-option">
                <input
                  type="radio"
                  name="correct-answer"
                  checked={option.is_correct}
                  onChange={() =>
                    updateOption(index, "is_correct", true)
                  }
                />
                {option.option_label}
              </label>

              <input
                type="text"
                value={option.option_text}
                placeholder={`Answer option ${option.option_label}`}
                onChange={(event) =>
                  updateOption(index, "option_text", event.target.value)
                }
              />

              <button
                type="button"
                className="remove-option"
                onClick={() => removeOption(index)}
                disabled={form.options.length <= 2}
                title="Remove option"
              >
                Remove
              </button>
            </div>
          ))}

          <label>Explanation (optional)</label>
          <textarea
            rows="3"
            value={form.explanation}
            onChange={(event) =>
              updateField("explanation", event.target.value)
            }
            placeholder="Explain why the correct answer is right..."
          />

          <div className="question-editor-actions">
            <button
              className="button button-outline"
              onClick={() => saveQuestion(false)}
              disabled={saving}
            >
              {saving ? "Saving..." : "Save Draft"}
            </button>

            <button
              className="button button-primary"
              onClick={() => saveQuestion(true)}
              disabled={saving}
            >
              {saving ? "Processing..." : "Submit for Approval"}
            </button>
          </div>
        </div>
      )}

      <div className="question-submission-heading">
        <div>
          <h3>My Question Submissions</h3>
          <p>Track the questions you have created.</p>
        </div>

        <button
          className="button button-outline"
          onClick={loadSubmissions}
          disabled={loading}
        >
          Refresh
        </button>
      </div>

      {loading ? (
        <p>Loading your question submissions...</p>
      ) : submissions.length === 0 ? (
        <div className="question-empty">
          <p>You haven't created any questions yet.</p>
        </div>
      ) : (
        <div className="question-submission-list">
          {submissions.map((submission) => (
            <article
              className="question-submission-card"
              key={submission.id}
            >
              <div className="question-submission-top">
                <span className={statusClass(submission.status)}>
                  {(submission.status || "DRAFT").replaceAll("_", " ")}
                </span>
                <span>{submission.difficulty} · {submission.marks} mark(s)</span>
              </div>

              <h4>{submission.question_text}</h4>
              <p>
                <strong>Examination:</strong>{" "}
                {submission.examination_title || "Assigned examination"}
              </p>

              {submission.review_feedback && (
                <div className="question-review-feedback">
                  <strong>Administrator feedback</strong>
                  <p>{submission.review_feedback}</p>
                </div>
              )}

              {submission.approved_question_id && (
                <p className="approved-question-reference">
                  Official question ID: {submission.approved_question_id}
                </p>
              )}

              {(submission.status === "DRAFT" ||
                submission.status === "REJECTED") && (
                <div className="question-submission-actions">
                  <button
                    className="button button-outline"
                    onClick={() => editQuestion(submission)}
                  >
                    Edit
                  </button>

                  {submission.status === "DRAFT" && (
                    <button
                      className="button button-primary"
                      onClick={async () => {
                        setSaving(true);
                        setError("");
                        setMessage("");

                        try {
                          await submitTeacherQuestionSubmission(
                            submission.id
                          );
                          setMessage("Question submitted for review.");
                          await loadSubmissions();
                        } catch (err) {
                          setError(getErrorMessage(err));
                        } finally {
                          setSaving(false);
                        }
                      }}
                      disabled={saving}
                    >
                      Submit for Approval
                    </button>
                  )}
                </div>
              )}
            </article>
          ))}
        </div>
      )}
    </section>
  );
}
