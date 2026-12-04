
import { useEffect, useState } from "react";
import {
  getTeachers,
  createTeacher,
  updateTeacher,
  getTeacherCompetitionAssignments,
  createTeacherCompetitionAssignment,
  getTeacherExaminationAssignments,
  createTeacherExaminationAssignment,
  getCompetitions,
  getExaminations,
} from "./api/client";
import "./TeacherManagement.css";
import QuestionApprovals from "./QuestionApprovals";

const initialForm = {
  username: "",
  password: "",
  first_name: "",
  last_name: "",
  email: "",
  phone_number: "",
  qualification: "",
  specialization: "",
  school_name: "",
  date_of_birth: "",
  date_employed: "",
  address: "",
  bio: "",
};

function getList(data) {
  return Array.isArray(data) ? data : data?.results || [];
}

export default function TeacherManagement({ onBack }) {
  const [teachers, setTeachers] = useState([]);
  const [competitions, setCompetitions] = useState([]);
  const [examinations, setExaminations] = useState([]);
  const [competitionAssignments, setCompetitionAssignments] = useState([]);
  const [examinationAssignments, setExaminationAssignments] = useState([]);

  const [form, setForm] = useState(initialForm);
  const [editingTeacher, setEditingTeacher] = useState(null);
  const [selectedTeacher, setSelectedTeacher] = useState("");
  const [selectedCategory, setSelectedCategory] = useState("");
  const [selectedExamination, setSelectedExamination] = useState("");

  const [activeTab, setActiveTab] = useState("teachers");
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  function clearMessages() {
    setMessage("");
    setError("");
  }

  async function loadData() {
    setLoading(true);
    clearMessages();

    try {
      const [
        teacherData,
        competitionData,
        examinationData,
        competitionAssignmentData,
        examinationAssignmentData,
      ] = await Promise.all([
        getTeachers(),
        getCompetitions(),
        getExaminations(),
        getTeacherCompetitionAssignments(),
        getTeacherExaminationAssignments(),
      ]);

      setTeachers(getList(teacherData));
      setCompetitions(getList(competitionData));
      setExaminations(getList(examinationData));
      setCompetitionAssignments(getList(competitionAssignmentData));
      setExaminationAssignments(getList(examinationAssignmentData));
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadData();
  }, []);

  function updateField(field, value) {
    setForm((previous) => ({
      ...previous,
      [field]: value,
    }));
  }

  function startEdit(teacher) {
    clearMessages();
    setEditingTeacher(teacher);
    setForm({
      ...initialForm,
      first_name: teacher.user?.first_name || "",
      last_name: teacher.user?.last_name || "",
      email: teacher.user?.email || "",
      phone_number: teacher.user?.phone_number || "",
      qualification: teacher.qualification || "",
      specialization: teacher.specialization || "",
      school_name: teacher.school_name || "",
      date_of_birth: teacher.date_of_birth || "",
      date_employed: teacher.date_employed || "",
      address: teacher.address || "",
      bio: teacher.bio || "",
    });
    setActiveTab("form");
  }

  function resetForm() {
    setForm(initialForm);
    setEditingTeacher(null);
  }

  async function handleSubmit(event) {
    event.preventDefault();
    clearMessages();
    setSaving(true);

    try {
      if (editingTeacher) {
        const payload = {
          first_name: form.first_name,
          last_name: form.last_name,
          email: form.email,
          phone_number: form.phone_number,
          qualification: form.qualification,
          specialization: form.specialization,
          school_name: form.school_name,
          date_of_birth: form.date_of_birth || null,
          date_employed: form.date_employed || null,
          address: form.address,
          bio: form.bio,
        };

        await updateTeacher(editingTeacher.id, payload);
        setMessage("Teacher profile updated successfully.");
      } else {
        const payload = {
          ...form,
          date_of_birth: form.date_of_birth || null,
          date_employed: form.date_employed || null,
        };

        await createTeacher(payload);
        setMessage("Teacher account created successfully.");
      }

      resetForm();
      setActiveTab("teachers");
      await loadData();
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  }

  async function handleCompetitionAssignment(event) {
    event.preventDefault();
    clearMessages();

    if (!selectedTeacher || !selectedCategory) {
      setError("Select a teacher and competition category.");
      return;
    }

    setSaving(true);

    try {
      await createTeacherCompetitionAssignment(
        Number(selectedTeacher),
        Number(selectedCategory)
      );

      setSelectedTeacher("");
      setSelectedCategory("");
      setMessage("Competition assignment created successfully.");
      await loadData();
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  }

  async function handleExaminationAssignment(event) {
    event.preventDefault();
    clearMessages();

    if (!selectedTeacher || !selectedExamination) {
      setError("Select a teacher and examination.");
      return;
    }

    setSaving(true);

    try {
      await createTeacherExaminationAssignment(
        Number(selectedTeacher),
        Number(selectedExamination)
      );

      setSelectedTeacher("");
      setSelectedExamination("");
      setMessage("Examination assignment created successfully.");
      await loadData();
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  }

  const activeTeachers = teachers.filter(
    (teacher) => teacher.is_active && teacher.user?.is_active
  );

  const categories = competitions.flatMap((competition) =>
    (competition.categories || []).map((category) => ({
      ...category,
      competition_name: competition.name,
    }))
  );

  if (loading) {
    return (
      <section className="teacher-management">
        <p className="loading-text">Loading Teacher Management...</p>
      </section>
    );
  }

  return (
    <section className="teacher-management">
      <div className="teacher-management-heading">
        <div>
          <span className="eyebrow">BEARILLY ADMINISTRATION</span>
          <h1>Teacher Management</h1>
          <p>Manage teacher accounts, profiles and academic assignments.</p>
        </div>

        <button className="button button-outline" onClick={onBack}>
          ← Back to Dashboard
        </button>
      </div>

      {message && <div className="alert alert-success">{message}</div>}
      {error && <div className="alert alert-error">{error}</div>}

      <div className="teacher-stat-grid">
        <article className="teacher-stat-card">
          <span>Total Teachers</span>
          <strong>{teachers.length}</strong>
        </article>

        <article className="teacher-stat-card">
          <span>Active Teachers</span>
          <strong>{activeTeachers.length}</strong>
        </article>

        <article className="teacher-stat-card">
          <span>Competition Assignments</span>
          <strong>{competitionAssignments.length}</strong>
        </article>

        <article className="teacher-stat-card">
          <span>Examination Assignments</span>
          <strong>{examinationAssignments.length}</strong>
        </article>
      </div>

      <div className="teacher-tabs">
        <button
          className={activeTab === "teachers" ? "active" : ""}
          onClick={() => {
            clearMessages();
            setActiveTab("teachers");
          }}
        >
          Teacher Directory
        </button>

        <button
          className={activeTab === "form" ? "active" : ""}
          onClick={() => {
            clearMessages();
            resetForm();
            setActiveTab("form");
          }}
        >
          Add Teacher
        </button>

        <button
          className={activeTab === "competition" ? "active" : ""}
          onClick={() => {
            clearMessages();
            setActiveTab("competition");
          }}
        >
          Competition Assignments
        </button>

        <button
          className={activeTab === "examination" ? "active" : ""}
          onClick={() => {
            clearMessages();
            setActiveTab("examination");
          }}
        >
          Examination Assignments
        </button>

        <button
          className={activeTab === "approvals" ? "active" : ""}
          onClick={() => {
            clearMessages();
            setActiveTab("approvals");
          }}
        >
          Question Approvals
        </button>
      </div>

      {activeTab === "teachers" && (
        <div className="teacher-panel">
          <div className="teacher-panel-heading">
            <h2>Teacher Directory</h2>

            <button
              className="button button-primary"
              onClick={() => {
                resetForm();
                setActiveTab("form");
              }}
            >
              + Add New Teacher
            </button>
          </div>

          {teachers.length === 0 ? (
            <div className="empty-state">
              <h3>No teachers registered yet</h3>
              <p>Create the first BEARILLY teacher account.</p>
            </div>
          ) : (
            <div className="teacher-table-wrap">
              <table className="teacher-table">
                <thead>
                  <tr>
                    <th>Employee Number</th>
                    <th>Teacher</th>
                    <th>Email</th>
                    <th>Specialization</th>
                    <th>School</th>
                    <th>Status</th>
                    <th>Action</th>
                  </tr>
                </thead>

                <tbody>
                  {teachers.map((teacher) => (
                    <tr key={teacher.id}>
                      <td>{teacher.employee_number}</td>
                      <td>
                        {teacher.user?.first_name} {teacher.user?.last_name}
                      </td>
                      <td>{teacher.user?.email}</td>
                      <td>{teacher.specialization || "Not specified"}</td>
                      <td>{teacher.school_name || "Not specified"}</td>
                      <td>
                        <span
                          className={
                            teacher.is_active && teacher.user?.is_active
                              ? "teacher-status active"
                              : "teacher-status inactive"
                          }
                        >
                          {teacher.is_active && teacher.user?.is_active
                            ? "Active"
                            : "Inactive"}
                        </span>
                      </td>
                      <td>
                        <button
                          className="text-button"
                          onClick={() => startEdit(teacher)}
                        >
                          Edit Profile
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}

      {activeTab === "form" && (
        <div className="teacher-panel">
          <h2>
            {editingTeacher
              ? "Update Teacher Profile"
              : "Create Teacher Account"}
          </h2>

          <form className="teacher-form" onSubmit={handleSubmit}>
            {!editingTeacher && (
              <div className="teacher-form-section">
                <h3>Account Credentials</h3>

                <div className="teacher-form-grid">
                  <label>
                    Username *
                    <input
                      required
                      value={form.username}
                      onChange={(event) =>
                        updateField("username", event.target.value)
                      }
                    />
                  </label>

                  <label>
                    Temporary Password *
                    <input
                      type="password"
                      required
                      minLength="8"
                      value={form.password}
                      onChange={(event) =>
                        updateField("password", event.target.value)
                      }
                    />
                  </label>
                </div>
              </div>
            )}

            <div className="teacher-form-section">
              <h3>Personal Information</h3>

              <div className="teacher-form-grid">
                <label>
                  First Name *
                  <input
                    required
                    value={form.first_name}
                    onChange={(event) =>
                      updateField("first_name", event.target.value)
                    }
                  />
                </label>

                <label>
                  Last Name *
                  <input
                    required
                    value={form.last_name}
                    onChange={(event) =>
                      updateField("last_name", event.target.value)
                    }
                  />
                </label>

                <label>
                  Email Address *
                  <input
                    type="email"
                    required
                    value={form.email}
                    onChange={(event) =>
                      updateField("email", event.target.value)
                    }
                  />
                </label>

                <label>
                  Phone Number
                  <input
                    value={form.phone_number}
                    onChange={(event) =>
                      updateField("phone_number", event.target.value)
                    }
                  />
                </label>

                <label>
                  Date of Birth
                  <input
                    type="date"
                    value={form.date_of_birth}
                    onChange={(event) =>
                      updateField("date_of_birth", event.target.value)
                    }
                  />
                </label>

                <label>
                  Employment Date
                  <input
                    type="date"
                    value={form.date_employed}
                    onChange={(event) =>
                      updateField("date_employed", event.target.value)
                    }
                  />
                </label>
              </div>
            </div>

            <div className="teacher-form-section">
              <h3>Professional Information</h3>

              <div className="teacher-form-grid">
                <label>
                  Qualification
                  <input
                    value={form.qualification}
                    onChange={(event) =>
                      updateField("qualification", event.target.value)
                    }
                    placeholder="Example: B.Ed, M.Ed"
                  />
                </label>

                <label>
                  Specialization
                  <input
                    value={form.specialization}
                    onChange={(event) =>
                      updateField("specialization", event.target.value)
                    }
                    placeholder="Example: Mathematics"
                  />
                </label>

                <label className="teacher-form-full">
                  School / Institution
                  <input
                    value={form.school_name}
                    onChange={(event) =>
                      updateField("school_name", event.target.value)
                    }
                  />
                </label>

                <label className="teacher-form-full">
                  Address
                  <textarea
                    rows="3"
                    value={form.address}
                    onChange={(event) =>
                      updateField("address", event.target.value)
                    }
                  />
                </label>

                <label className="teacher-form-full">
                  Professional Biography
                  <textarea
                    rows="4"
                    value={form.bio}
                    onChange={(event) =>
                      updateField("bio", event.target.value)
                    }
                  />
                </label>
              </div>
            </div>

            <div className="teacher-form-actions">
              <button
                type="button"
                className="button button-outline"
                onClick={() => {
                  resetForm();
                  setActiveTab("teachers");
                }}
              >
                Cancel
              </button>

              <button
                type="submit"
                className="button button-primary"
                disabled={saving}
              >
                {saving
                  ? "Saving..."
                  : editingTeacher
                    ? "Save Teacher Changes"
                    : "Create Teacher Account"}
              </button>
            </div>
          </form>
        </div>
      )}

      {activeTab === "competition" && (
        <div className="teacher-panel">
          <h2>Assign Teachers to Competition Categories</h2>

          <form
            className="teacher-assignment-form"
            onSubmit={handleCompetitionAssignment}
          >
            <label>
              Select Teacher
              <select
                required
                value={selectedTeacher}
                onChange={(event) => setSelectedTeacher(event.target.value)}
              >
                <option value="">Choose teacher</option>
                {activeTeachers.map((teacher) => (
                  <option key={teacher.id} value={teacher.id}>
                    {teacher.user?.first_name} {teacher.user?.last_name} —{" "}
                    {teacher.employee_number}
                  </option>
                ))}
              </select>
            </label>

            <label>
              Competition Category
              <select
                required
                value={selectedCategory}
                onChange={(event) => setSelectedCategory(event.target.value)}
              >
                <option value="">Choose category</option>
                {categories.map((category) => (
                  <option key={category.id} value={category.id}>
                    {category.competition_name} —{" "}
                    {category.level_display || category.level}
                  </option>
                ))}
              </select>
            </label>

            <button
              className="button button-primary"
              disabled={
                saving || !activeTeachers.length || !categories.length
              }
            >
              {saving ? "Assigning..." : "Assign Teacher"}
            </button>
          </form>

          <h3>Existing Competition Assignments</h3>

          {competitionAssignments.length === 0 ? (
            <p>No competition assignments have been created.</p>
          ) : (
            <div className="teacher-assignment-list">
              {competitionAssignments.map((assignment) => (
                <article key={assignment.id}>
                  <strong>{assignment.teacher_name}</strong>
                  <span>{assignment.competition_name}</span>
                  <small>{assignment.category_name}</small>
                </article>
              ))}
            </div>
          )}
        </div>
      )}

      {activeTab === "examination" && (
        <div className="teacher-panel">
          <h2>Assign Teachers to Examinations</h2>

          <form
            className="teacher-assignment-form"
            onSubmit={handleExaminationAssignment}
          >
            <label>
              Select Teacher
              <select
                required
                value={selectedTeacher}
                onChange={(event) => setSelectedTeacher(event.target.value)}
              >
                <option value="">Choose teacher</option>
                {activeTeachers.map((teacher) => (
                  <option key={teacher.id} value={teacher.id}>
                    {teacher.user?.first_name} {teacher.user?.last_name} —{" "}
                    {teacher.employee_number}
                  </option>
                ))}
              </select>
            </label>

            <label>
              Select Examination
              <select
                required
                value={selectedExamination}
                onChange={(event) =>
                  setSelectedExamination(event.target.value)
                }
              >
                <option value="">Choose examination</option>
                {examinations.map((examination) => (
                  <option key={examination.id} value={examination.id}>
                    {examination.title}
                  </option>
                ))}
              </select>
            </label>

            <button
              className="button button-primary"
              disabled={
                saving || !activeTeachers.length || !examinations.length
              }
            >
              {saving ? "Assigning..." : "Assign Teacher"}
            </button>
          </form>

          <h3>Existing Examination Assignments</h3>

          {examinationAssignments.length === 0 ? (
            <p>No examination assignments have been created.</p>
          ) : (
            <div className="teacher-assignment-list">
              {examinationAssignments.map((assignment) => (
                <article key={assignment.id}>
                  <strong>{assignment.teacher_name}</strong>
                  <span>{assignment.examination_title}</span>
                </article>
              ))}
            </div>
          )}
        </div>
      )}

      {activeTab === "approvals" && (
        <div className="teacher-panel">
          <QuestionApprovals />
        </div>
      )}

      <div className="teacher-management-footer">
        <button
          className="button button-outline"
          onClick={loadData}
          disabled={loading}
        >
          Refresh Teacher Data
        </button>
      </div>
    </section>
  );
}
