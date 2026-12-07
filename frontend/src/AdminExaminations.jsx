
import { useCallback, useEffect, useMemo, useState } from "react";
import "./AdminExaminations.css";

import {
  getCompetitionCategories,
  getAdminExaminations,
  createAdminExamination,
  updateAdminExamination,
  deleteAdminExamination,
  getAdminQuestions,
  createAdminQuestion,
  updateAdminQuestion,
  getAdminAnswerOptions,
  createAdminAnswerOption,
  updateAdminAnswerOption,
  deleteAdminAnswerOption,
  getAdminExaminationAttempts,
} from "./api/client";

const EMPTY_EXAM = {
  title: "",
  description: "",
  competition_category: "",
  total_questions: 40,
  duration_minutes: 60,
  randomize_questions: true,
  randomize_options: true,
  is_published: false,
  answer_release_delay_hours: 24,
};

const EMPTY_QUESTION = {
  category: "",
  question_text: "",
  explanation: "",
  difficulty: "MEDIUM",
  marks: 1,
  is_active: true,
};

const EMPTY_OPTION = {
  question: "",
  option_label: "A",
  option_text: "",
  is_correct: false,
};

function getRows(response) {
  if (Array.isArray(response)) return response;
  if (Array.isArray(response?.results)) return response.results;
  if (Array.isArray(response?.data)) return response.data;
  return [];
}

function getErrorMessage(error) {
  if (error?.message) return error.message;
  return "Something went wrong. Please try again.";
}

function formatDate(value) {
  if (!value) return "—";

  const date = new Date(value);

  if (Number.isNaN(date.getTime())) return "—";

  return date.toLocaleString();
}

function AdminExaminations({ onBack }) {
  const [activeTab, setActiveTab] = useState("overview");

  const [examinations, setExaminations] = useState([]);
  const [questions, setQuestions] = useState([]);
  const [attempts, setAttempts] = useState([]);
  const [categories, setCategories] = useState([]);
  const [options, setOptions] = useState([]);

  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const [examForm, setExamForm] = useState(EMPTY_EXAM);
  const [editingExam, setEditingExam] = useState(null);

  const [questionForm, setQuestionForm] =
    useState(EMPTY_QUESTION);
  const [editingQuestion, setEditingQuestion] = useState(null);

  const [optionForm, setOptionForm] = useState(EMPTY_OPTION);
  const [selectedQuestion, setSelectedQuestion] = useState("");
  const [editingOption, setEditingOption] = useState(null);

  const [attemptFilters, setAttemptFilters] = useState({
    status: "",
    registration_number: "",
  });

  const [questionFilter, setQuestionFilter] = useState("");

  const loadData = useCallback(async () => {
    setLoading(true);
    setError("");

    try {
      const [
        examResponse,
        questionResponse,
        attemptResponse,
        categoryResponse,
      ] = await Promise.all([
        getAdminExaminations(),
        getAdminQuestions(),
        getAdminExaminationAttempts(),
        getCompetitionCategories(),
      ]);

      setExaminations(getRows(examResponse));
      setQuestions(getRows(questionResponse));
      setAttempts(getRows(attemptResponse));
      setCategories(getRows(categoryResponse));
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const activeExaminations = useMemo(
    () => examinations.filter((exam) => exam.is_published),
    [examinations]
  );

  const activeQuestions = useMemo(
    () => questions.filter((question) => question.is_active),
    [questions]
  );

  const filteredQuestions = useMemo(() => {
    if (!questionFilter) return questions;

    return questions.filter(
      (question) =>
        String(question.category) === String(questionFilter)
    );
  }, [questions, questionFilter]);

  const filteredAttempts = useMemo(() => {
    return attempts.filter((attempt) => {
      const matchesStatus =
        !attemptFilters.status ||
        attempt.status === attemptFilters.status;

      const registrationNumber =
        attempt.registration_number || "";

      const matchesRegistration =
        !attemptFilters.registration_number ||
        registrationNumber
          .toLowerCase()
          .includes(
            attemptFilters.registration_number.toLowerCase()
          );

      return matchesStatus && matchesRegistration;
    });
  }, [attempts, attemptFilters]);

  function showSuccess(message) {
    setSuccess(message);
    setError("");
  }

  function clearMessages() {
    setError("");
    setSuccess("");
  }

  function updateExamField(field, value) {
    setExamForm((previous) => ({
      ...previous,
      [field]: value,
    }));
  }

  function updateQuestionField(field, value) {
    setQuestionForm((previous) => ({
      ...previous,
      [field]: value,
    }));
  }

  async function handleExamSubmit(event) {
    event.preventDefault();
    clearMessages();

    if (!examForm.competition_category) {
      setError("Please select an examination category.");
      return;
    }

    setSaving(true);

    try {
      const payload = {
        ...examForm,
        total_questions: Number(examForm.total_questions),
        duration_minutes: Number(examForm.duration_minutes),
        answer_release_delay_hours: Number(
          examForm.answer_release_delay_hours
        ),
        competition_category: Number(
          examForm.competition_category
        ),
      };

      if (editingExam) {
        await updateAdminExamination(editingExam.id, payload);
        showSuccess("Examination updated successfully.");
      } else {
        await createAdminExamination(payload);
        showSuccess("Examination created successfully.");
      }

      setExamForm(EMPTY_EXAM);
      setEditingExam(null);

      await loadData();
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setSaving(false);
    }
  }

  function startExamEdit(exam) {
    setEditingExam(exam);

    setExamForm({
      title: exam.title || "",
      description: exam.description || "",
      competition_category:
        exam.competition_category || "",
      total_questions: exam.total_questions ?? 40,
      duration_minutes: exam.duration_minutes ?? 60,
      randomize_questions:
        exam.randomize_questions ?? true,
      randomize_options: exam.randomize_options ?? true,
      is_published: exam.is_published ?? false,
      answer_release_delay_hours:
        exam.answer_release_delay_hours ?? 24,
    });

    setActiveTab("examinations");
    clearMessages();
    window.scrollTo({ top: 0, behavior: "smooth" });
  }

  async function handleExamDelete(exam) {
    const confirmed = window.confirm(
      `Delete "${exam.title}"? This action may be blocked if students have already attempted this examination.`
    );

    if (!confirmed) return;

    clearMessages();

    try {
      await deleteAdminExamination(exam.id);
      showSuccess("Examination deleted successfully.");
      await loadData();
    } catch (err) {
      setError(getErrorMessage(err));
    }
  }

  async function handleQuestionSubmit(event) {
    event.preventDefault();
    clearMessages();

    if (!questionForm.category) {
      setError("Please select a question category.");
      return;
    }

    setSaving(true);

    try {
      const payload = {
        ...questionForm,
        category: Number(questionForm.category),
        marks: Number(questionForm.marks),
      };

      if (editingQuestion) {
        await updateAdminQuestion(
          editingQuestion.id,
          payload
        );
        showSuccess("Question updated successfully.");
      } else {
        const created = await createAdminQuestion(payload);
        showSuccess("Question created. You can now add its answer options.");

        if (created?.id) {
          setSelectedQuestion(String(created.id));
          setEditingOption(null);
          setOptionForm({
            ...EMPTY_OPTION,
            question: String(created.id),
          });
          await loadOptions(created.id);
        }
      }

      setQuestionForm(EMPTY_QUESTION);
      setEditingQuestion(null);

      await loadData();
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setSaving(false);
    }
  }

  function startQuestionEdit(question) {
    setEditingQuestion(question);

    setQuestionForm({
      category: question.category || "",
      question_text: question.question_text || "",
      explanation: question.explanation || "",
      difficulty: question.difficulty || "MEDIUM",
      marks: question.marks ?? 1,
      is_active: question.is_active ?? true,
    });

    setActiveTab("questions");
    clearMessages();
    window.scrollTo({ top: 0, behavior: "smooth" });
  }

  async function toggleQuestion(question) {
    clearMessages();

    try {
      await updateAdminQuestion(question.id, {
        is_active: !question.is_active,
      });

      showSuccess(
        question.is_active
          ? "Question deactivated."
          : "Question activated."
      );

      await loadData();
    } catch (err) {
      setError(getErrorMessage(err));
    }
  }

  async function loadOptions(questionId) {
    if (!questionId) {
      setOptions([]);
      return;
    }

    try {
      const response = await getAdminAnswerOptions(questionId);
      setOptions(getRows(response));
    } catch (err) {
      setError(getErrorMessage(err));
    }
  }

  async function handleQuestionSelection(questionId) {
    setSelectedQuestion(questionId);
    setEditingOption(null);
    clearMessages();

    setOptionForm({
      ...EMPTY_OPTION,
      question: questionId,
    });

    await loadOptions(questionId);
  }

  function startOptionEdit(option) {
    setEditingOption(option);

    setOptionForm({
      question: String(selectedQuestion),
      option_label: option.option_label || "A",
      option_text: option.option_text || "",
      is_correct: option.is_correct ?? false,
    });

    clearMessages();
  }

  function cancelOptionEdit() {
    setEditingOption(null);

    setOptionForm({
      ...EMPTY_OPTION,
      question: selectedQuestion,
    });

    clearMessages();
  }

  async function handleOptionSubmit(event) {
    event.preventDefault();
    clearMessages();

    if (!selectedQuestion) {
      setError("Select a question before adding an answer option.");
      return;
    }

    if (!optionForm.option_text.trim()) {
      setError("Enter the answer option text.");
      return;
    }

    setSaving(true);

    try {
      const payload = {
        ...optionForm,
        question: Number(selectedQuestion),
        option_text: optionForm.option_text.trim(),
      };

      if (editingOption) {
        await updateAdminAnswerOption(
          editingOption.id,
          payload
        );

        showSuccess("Answer option updated successfully.");
      } else {
        await createAdminAnswerOption(payload);

        showSuccess("Answer option added successfully.");
      }

      setEditingOption(null);

      setOptionForm({
        ...EMPTY_OPTION,
        question: selectedQuestion,
      });

      await loadOptions(selectedQuestion);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setSaving(false);
    }
  }

  async function handleOptionDelete(option) {
    const confirmed = window.confirm(
      `Delete option ${option.option_label} (${option.option_text})? This may be blocked if the question has already been used in an examination.`
    );

    if (!confirmed) return;

    clearMessages();
    setSaving(true);

    try {
      await deleteAdminAnswerOption(option.id);

      if (editingOption?.id === option.id) {
        setEditingOption(null);
        setOptionForm({
          ...EMPTY_OPTION,
          question: selectedQuestion,
        });
      }

      showSuccess("Answer option deleted successfully.");

      await loadOptions(selectedQuestion);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setSaving(false);
    }
  }

  async function refreshAttempts() {
    clearMessages();

    setLoading(true);

    try {
      const filters = {};

      if (attemptFilters.status) {
        filters.status = attemptFilters.status;
      }

      if (attemptFilters.registration_number) {
        filters.registration_number =
          attemptFilters.registration_number;
      }

      const response =
        await getAdminExaminationAttempts(filters);

      setAttempts(getRows(response));
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }

  function cancelExamEdit() {
    setEditingExam(null);
    setExamForm(EMPTY_EXAM);
  }

  function cancelQuestionEdit() {
    setEditingQuestion(null);
    setQuestionForm(EMPTY_QUESTION);
  }

  return (
    <main className="admin-exam-page">
      <header className="admin-exam-header">
        <div>
          <p className="admin-exam-eyebrow">
            BEARILLY ADMINISTRATION
          </p>

          <h1>Examination Workspace</h1>

          <p>
            Manage examinations, questions, answer options,
            and student examination performance.
          </p>
        </div>

        <button
          type="button"
          className="exam-secondary-button"
          onClick={onBack}
        >
          ← Back to Dashboard
        </button>
      </header>

      {error && (
        <div className="exam-alert exam-alert-error">
          {error}
        </div>
      )}

      {success && (
        <div className="exam-alert exam-alert-success">
          {success}
        </div>
      )}

      <nav className="exam-tabs">
        {[
          ["overview", "Overview"],
          ["examinations", "Examinations"],
          ["questions", "Question Bank"],
          ["attempts", "Student Attempts"],
        ].map(([value, label]) => (
          <button
            type="button"
            key={value}
            className={
              activeTab === value
                ? "exam-tab active"
                : "exam-tab"
            }
            onClick={() => {
              setActiveTab(value);
              clearMessages();
            }}
          >
            {label}
          </button>
        ))}
      </nav>

      {loading && (
        <p className="exam-loading">Loading examination data...</p>
      )}

      {!loading && activeTab === "overview" && (
        <section className="exam-section">
          <h2>Workspace Overview</h2>

          <div className="exam-stat-grid">
            <article className="exam-stat-card">
              <span>Total Examinations</span>
              <strong>{examinations.length}</strong>
            </article>

            <article className="exam-stat-card">
              <span>Published Examinations</span>
              <strong>{activeExaminations.length}</strong>
            </article>

            <article className="exam-stat-card">
              <span>Question Bank</span>
              <strong>{questions.length}</strong>
            </article>

            <article className="exam-stat-card">
              <span>Active Questions</span>
              <strong>{activeQuestions.length}</strong>
            </article>

            <article className="exam-stat-card">
              <span>Student Attempts</span>
              <strong>{attempts.length}</strong>
            </article>
          </div>

          <div className="exam-panel">
            <h3>Quick Actions</h3>

            <div className="exam-action-grid">
              <button
                type="button"
                onClick={() => setActiveTab("examinations")}
              >
                + Create Examination
              </button>

              <button
                type="button"
                onClick={() => setActiveTab("questions")}
              >
                + Add Question
              </button>

              <button
                type="button"
                onClick={() => setActiveTab("attempts")}
              >
                View Student Attempts
              </button>
            </div>
          </div>
        </section>
      )}

      {!loading && activeTab === "examinations" && (
        <section className="exam-section">
          <div className="exam-section-heading">
            <div>
              <h2>
                {editingExam ? "Edit Examination" : "Create Examination"}
              </h2>
              <p>
                Configure the examination settings and publication status.
              </p>
            </div>
          </div>

          <form className="exam-form" onSubmit={handleExamSubmit}>
            <label>
              Examination Title
              <input
                required
                value={examForm.title}
                onChange={(event) =>
                  updateExamField("title", event.target.value)
                }
                placeholder="e.g. BEARILLY Mathematics Challenge"
              />
            </label>

            <label>
              Competition Category
              <select
                required
                value={examForm.competition_category}
                onChange={(event) =>
                  updateExamField(
                    "competition_category",
                    event.target.value
                  )
                }
              >
                <option value="">Select a category</option>

                {categories.map((category) => (
                  <option key={category.id} value={category.id}>
                    {category.level_display ||
                      category.level ||
                      `Category ${category.id}`}
                  </option>
                ))}
              </select>
            </label>

            <label className="exam-full-width">
              Description
              <textarea
                rows="3"
                value={examForm.description}
                onChange={(event) =>
                  updateExamField("description", event.target.value)
                }
                placeholder="Describe this examination..."
              />
            </label>

            <label>
              Total Questions
              <input
                type="number"
                min="1"
                required
                value={examForm.total_questions}
                onChange={(event) =>
                  updateExamField("total_questions", event.target.value)
                }
              />
            </label>

            <label>
              Duration (minutes)
              <input
                type="number"
                min="1"
                required
                value={examForm.duration_minutes}
                onChange={(event) =>
                  updateExamField("duration_minutes", event.target.value)
                }
              />
            </label>

            <label>
              Answer Release Delay (hours)
              <input
                type="number"
                min="0"
                value={examForm.answer_release_delay_hours}
                onChange={(event) =>
                  updateExamField(
                    "answer_release_delay_hours",
                    event.target.value
                  )
                }
              />
            </label>

            <div className="exam-checkbox-group">
              <label>
                <input
                  type="checkbox"
                  checked={examForm.randomize_questions}
                  onChange={(event) =>
                    updateExamField(
                      "randomize_questions",
                      event.target.checked
                    )
                  }
                />
                Randomize Questions
              </label>

              <label>
                <input
                  type="checkbox"
                  checked={examForm.randomize_options}
                  onChange={(event) =>
                    updateExamField(
                      "randomize_options",
                      event.target.checked
                    )
                  }
                />
                Randomize Answer Options
              </label>

              <label>
                <input
                  type="checkbox"
                  checked={examForm.is_published}
                  onChange={(event) =>
                    updateExamField(
                      "is_published",
                      event.target.checked
                    )
                  }
                />
                Publish Examination
              </label>
            </div>

            <div className="exam-form-actions exam-full-width">
              <button
                type="submit"
                className="exam-primary-button"
                disabled={saving}
              >
                {saving
                  ? "Saving..."
                  : editingExam
                    ? "Update Examination"
                    : "Create Examination"}
              </button>

              {editingExam && (
                <button
                  type="button"
                  className="exam-secondary-button"
                  onClick={cancelExamEdit}
                >
                  Cancel Editing
                </button>
              )}
            </div>
          </form>

          <div className="exam-panel">
            <h3>Existing Examinations</h3>

            {examinations.length === 0 ? (
              <p>No examinations have been created yet.</p>
            ) : (
              <div className="exam-table-wrapper">
                <table className="exam-table">
                  <thead>
                    <tr>
                      <th>Examination</th>
                      <th>Category</th>
                      <th>Questions</th>
                      <th>Duration</th>
                      <th>Status</th>
                      <th>Actions</th>
                    </tr>
                  </thead>

                  <tbody>
                    {examinations.map((exam) => (
                      <tr key={exam.id}>
                        <td>{exam.title}</td>
                        <td>
                          {exam.competition_category_name || "—"}
                        </td>
                        <td>{exam.total_questions}</td>
                        <td>{exam.duration_minutes} min</td>
                        <td>
                          <span
                            className={
                              exam.is_published
                                ? "exam-status published"
                                : "exam-status draft"
                            }
                          >
                            {exam.is_published ? "Published" : "Draft"}
                          </span>
                        </td>
                        <td>
                          <div className="exam-row-actions">
                            <button
                              type="button"
                              onClick={() => startExamEdit(exam)}
                            >
                              Edit
                            </button>

                            <button
                              type="button"
                              className="exam-danger-text"
                              onClick={() => handleExamDelete(exam)}
                            >
                              Delete
                            </button>
                          </div>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </section>
      )}

      {!loading && activeTab === "questions" && (
        <section className="exam-section">
          <h2>
            {editingQuestion ? "Edit Question" : "Question Bank"}
          </h2>

          <p>
            Create and maintain questions for the competition categories.
          </p>

          <form className="exam-form" onSubmit={handleQuestionSubmit}>
            <label>
              Question Category
              <select
                required
                value={questionForm.category}
                onChange={(event) =>
                  updateQuestionField("category", event.target.value)
                }
              >
                <option value="">Select a category</option>

                {categories.map((category) => (
                  <option key={category.id} value={category.id}>
                    {category.level_display ||
                      category.level ||
                      `Category ${category.id}`}
                  </option>
                ))}
              </select>
            </label>

            <label>
              Difficulty
              <select
                value={questionForm.difficulty}
                onChange={(event) =>
                  updateQuestionField("difficulty", event.target.value)
                }
              >
                <option value="EASY">Easy</option>
                <option value="MEDIUM">Medium</option>
                <option value="HARD">Hard</option>
              </select>
            </label>

            <label className="exam-full-width">
              Question Text
              <textarea
                required
                rows="4"
                value={questionForm.question_text}
                onChange={(event) =>
                  updateQuestionField("question_text", event.target.value)
                }
                placeholder="Enter the examination question..."
              />
            </label>

            <label>
              Marks
              <input
                type="number"
                min="1"
                required
                value={questionForm.marks}
                onChange={(event) =>
                  updateQuestionField("marks", event.target.value)
                }
              />
            </label>

            <label className="exam-full-width">
              Explanation (optional)
              <textarea
                rows="2"
                value={questionForm.explanation}
                onChange={(event) =>
                  updateQuestionField("explanation", event.target.value)
                }
                placeholder="Explain the correct answer..."
              />
            </label>

            <label className="exam-checkbox-single">
              <input
                type="checkbox"
                checked={questionForm.is_active}
                onChange={(event) =>
                  updateQuestionField("is_active", event.target.checked)
                }
              />
              Active Question
            </label>

            <div className="exam-form-actions exam-full-width">
              <button
                type="submit"
                className="exam-primary-button"
                disabled={saving}
              >
                {saving
                  ? "Saving..."
                  : editingQuestion
                    ? "Update Question"
                    : "Create Question"}
              </button>

              {editingQuestion && (
                <button
                  type="button"
                  className="exam-secondary-button"
                  onClick={cancelQuestionEdit}
                >
                  Cancel Editing
                </button>
              )}
            </div>
          </form>

          <div className="exam-panel">
            <div className="exam-section-heading">
              <h3>Question Bank</h3>

              <select
                className="exam-filter"
                value={questionFilter}
                onChange={(event) =>
                  setQuestionFilter(event.target.value)
                }
              >
                <option value="">All Categories</option>

                {categories.map((category) => (
                  <option key={category.id} value={category.id}>
                    {category.level_display || category.level}
                  </option>
                ))}
              </select>
            </div>

            {filteredQuestions.length === 0 ? (
              <p>No questions found for this selection.</p>
            ) : (
              <div className="exam-table-wrapper">
                <table className="exam-table">
                  <thead>
                    <tr>
                      <th>Question</th>
                      <th>Difficulty</th>
                      <th>Marks</th>
                      <th>Options</th>
                      <th>Status</th>
                      <th>Actions</th>
                    </tr>
                  </thead>

                  <tbody>
                    {filteredQuestions.map((question) => (
                      <tr key={question.id}>
                        <td className="exam-question-cell">
                          {question.question_text}
                        </td>
                        <td>{question.difficulty}</td>
                        <td>{question.marks}</td>
                        <td>{question.options_count ?? "—"}</td>
                        <td>
                          {question.is_active ? "Active" : "Inactive"}
                        </td>
                        <td>
                          <div className="exam-row-actions">
                            <button
                              type="button"
                              onClick={() => startQuestionEdit(question)}
                            >
                              Edit
                            </button>

                            <button
                              type="button"
                              onClick={() => toggleQuestion(question)}
                            >
                              {question.is_active
                                ? "Deactivate"
                                : "Activate"}
                            </button>
                          </div>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>

          <div className="exam-panel">
            <h3>Answer Option Manager</h3>

            <label className="exam-option-select">
              Select Question
              <select
                value={selectedQuestion}
                onChange={(event) =>
                  handleQuestionSelection(event.target.value)
                }
              >
                <option value="">Choose a question</option>

                {questions.map((question) => (
                  <option key={question.id} value={question.id}>
                    #{question.id} —{" "}
                    {question.question_text.slice(0, 90)}
                  </option>
                ))}
              </select>
            </label>

            {selectedQuestion && (
              <>
                <form
                  className="exam-option-form"
                  onSubmit={handleOptionSubmit}
                >
                  <label>
                    Option Label
                    <select
                      value={optionForm.option_label}
                      onChange={(event) =>
                        setOptionForm((previous) => ({
                          ...previous,
                          option_label: event.target.value,
                        }))
                      }
                    >
                      <option value="A">A</option>
                      <option value="B">B</option>
                      <option value="C">C</option>
                      <option value="D">D</option>
                      <option value="E">E</option>
                    </select>
                  </label>

                  <label className="exam-option-text">
                    Answer Text
                    <input
                      required
                      value={optionForm.option_text}
                      onChange={(event) =>
                        setOptionForm((previous) => ({
                          ...previous,
                          option_text: event.target.value,
                        }))
                      }
                      placeholder="Enter answer option..."
                    />
                  </label>

                  <label className="exam-correct-checkbox">
                    <input
                      type="checkbox"
                      checked={optionForm.is_correct}
                      onChange={(event) =>
                        setOptionForm((previous) => ({
                          ...previous,
                          is_correct: event.target.checked,
                        }))
                      }
                    />
                    Correct Answer
                  </label>

                  <div className="exam-form-actions">
                    <button
                      type="submit"
                      className="exam-primary-button"
                      disabled={saving}
                    >
                      {saving
                        ? "Saving..."
                        : editingOption
                          ? "Update Option"
                          : "Add Option"}
                    </button>

                    {editingOption && (
                      <button
                        type="button"
                        className="exam-secondary-button"
                        onClick={cancelOptionEdit}
                        disabled={saving}
                      >
                        Cancel Editing
                      </button>
                    )}
                  </div>
                </form>

                <div className="exam-option-list">
                  <h4>Existing Answer Options</h4>

                  {options.length === 0 ? (
                    <p>No answer options added yet.</p>
                  ) : (
                    options.map((option) => (
                      <div className="exam-option-item" key={option.id}>
                        <strong>{option.option_label}.</strong>

                        <span>{option.option_text}</span>

                        {option.is_correct && (
                          <span className="exam-correct-label">
                            Correct Answer
                          </span>
                        )}

                        <div className="exam-row-actions">
                          <button
                            type="button"
                            onClick={() => startOptionEdit(option)}
                            disabled={saving}
                          >
                            Edit
                          </button>

                          <button
                            type="button"
                            className="exam-danger-text"
                            onClick={() => handleOptionDelete(option)}
                            disabled={saving}
                          >
                            Delete
                          </button>
                        </div>
                      </div>
                    ))
                  )}
                </div>
              </>
            )}
          </div>
        </section>
      )}

      {!loading && activeTab === "attempts" && (
        <section className="exam-section">
          <h2>Student Examination Attempts</h2>

          <p>
            Monitor student participation, submissions, and examination results.
          </p>

          <div className="exam-filter-bar">
            <label>
              Attempt Status
              <select
                value={attemptFilters.status}
                onChange={(event) =>
                  setAttemptFilters((previous) => ({
                    ...previous,
                    status: event.target.value,
                  }))
                }
              >
                <option value="">All Statuses</option>
                <option value="IN_PROGRESS">In Progress</option>
                <option value="SUBMITTED">Submitted</option>
                <option value="GRADED">Graded</option>
                <option value="EXPIRED">Expired</option>
              </select>
            </label>

            <label>
              Registration Number
              <input
                value={attemptFilters.registration_number}
                onChange={(event) =>
                  setAttemptFilters((previous) => ({
                    ...previous,
                    registration_number: event.target.value,
                  }))
                }
                placeholder="Search registration number..."
              />
            </label>

            <button
              type="button"
              className="exam-primary-button"
              onClick={refreshAttempts}
              disabled={loading}
            >
              Apply Filters
            </button>

            <button
              type="button"
              className="exam-secondary-button"
              onClick={() => {
                setAttemptFilters({
                  status: "",
                  registration_number: "",
                });

                getAdminExaminationAttempts()
                  .then((response) => setAttempts(getRows(response)))
                  .catch((err) => setError(getErrorMessage(err)));
              }}
            >
              Clear Filters
            </button>
          </div>

          <div className="exam-panel">
            <p>
              Showing <strong>{filteredAttempts.length}</strong> attempt(s)
            </p>

            {filteredAttempts.length === 0 ? (
              <p>No examination attempts found.</p>
            ) : (
              <div className="exam-table-wrapper">
                <table className="exam-table">
                  <thead>
                    <tr>
                      <th>Student</th>
                      <th>Registration Number</th>
                      <th>Examination</th>
                      <th>Status</th>
                      <th>Started</th>
                      <th>Submitted</th>
                      <th>Marks</th>
                      <th>Percentage</th>
                      <th>Result</th>
                    </tr>
                  </thead>

                  <tbody>
                    {filteredAttempts.map((attempt) => (
                      <tr key={attempt.id}>
                        <td>{attempt.student_full_name || "—"}</td>
                        <td>{attempt.registration_number || "—"}</td>
                        <td>{attempt.examination_title || "—"}</td>
                        <td>{attempt.status || "—"}</td>
                        <td>{formatDate(attempt.started_at)}</td>
                        <td>{formatDate(attempt.submitted_at)}</td>
                        <td>{attempt.marks_obtained ?? "—"}</td>
                        <td>
                          {attempt.percentage != null
                            ? `${attempt.percentage}%`
                            : "—"}
                        </td>
                        <td>
                          {attempt.passed == null
                            ? "Pending"
                            : attempt.passed
                              ? "Passed"
                              : "Not Passed"}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </section>
      )}
    </main>
  );
}

export default AdminExaminations;
