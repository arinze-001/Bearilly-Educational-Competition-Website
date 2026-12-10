
import { useEffect, useState } from "react";
import BearillyPurpose from "./BearillyPurpose";
import {
  getMyLinkedStudents,
  getMyLinkedStudent,
} from "./api/client";
import "./GuardianPortal.css";

function getList(data) {
  return Array.isArray(data) ? data : data?.results || [];
}

function formatDate(value) {
  if (!value) return "Not provided";

  const date = new Date(value);

  if (Number.isNaN(date.getTime())) return value;

  return new Intl.DateTimeFormat("en-GB", {
    day: "2-digit",
    month: "long",
    year: "numeric",
  }).format(date);
}

export default function GuardianPortal({ user, onBack }) {
  const [students, setStudents] = useState([]);
  const [selectedStudent, setSelectedStudent] = useState(null);
  const [loading, setLoading] = useState(true);
  const [detailLoading, setDetailLoading] = useState(false);
  const [error, setError] = useState("");
  const [refreshing, setRefreshing] = useState(false);

  async function loadStudents(showRefresh = false) {
    if (showRefresh) {
      setRefreshing(true);
    } else {
      setLoading(true);
    }

    setError("");

    try {
      const data = await getMyLinkedStudents();
      setStudents(getList(data));
      setSelectedStudent(null);
    } catch (err) {
      setError(err.message || "Unable to load linked students.");
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }

  async function openStudent(studentId) {
    setDetailLoading(true);
    setError("");
    setSelectedStudent(null);

    try {
      const data = await getMyLinkedStudent(studentId);
      setSelectedStudent(data);
    } catch (err) {
      setError(err.message || "Unable to load student information.");
    } finally {
      setDetailLoading(false);
    }
  }

  useEffect(() => {
    loadStudents();
  }, []);

  const accountName =
    `${user?.first_name || ""} ${user?.last_name || ""}`.trim() ||
    user?.username ||
    "Guardian";

  const approvedCount = students.filter(
    (student) => student.is_approved
  ).length;

  if (loading) {
    return (
      <section className="guardian-portal">
        <div className="guardian-loading">
          Loading your guardian dashboard...
        </div>
      </section>
    );
  }

  return (
    <section className="guardian-portal">
      <div className="guardian-heading">
        <div>
          <span className="guardian-eyebrow">
            BEARILLY FAMILY PORTAL
          </span>

          <h1>Welcome, {accountName}!</h1>

          <p>
            Monitor the BEARILLY competition information for
            students connected to your guardian account.
          </p>
        </div>

        <span className="guardian-account-status">
          Guardian Account
        </span>
      </div>

      <BearillyPurpose />

      {error && (
        <div className="guardian-alert guardian-alert-error">
          {error}
        </div>
      )}

      <div className="guardian-summary-grid">
        <article className="guardian-summary-card">
          <span className="guardian-summary-icon">👨‍👩‍👧</span>
          <span className="guardian-summary-label">
            Linked Students
          </span>
          <strong>{students.length}</strong>
        </article>

        <article className="guardian-summary-card">
          <span className="guardian-summary-icon">✓</span>
          <span className="guardian-summary-label">
            Approved Profiles
          </span>
          <strong>{approvedCount}</strong>
        </article>

        <article className="guardian-summary-card">
          <span className="guardian-summary-icon">●</span>
          <span className="guardian-summary-label">
            Pending Approval
          </span>
          <strong>{students.length - approvedCount}</strong>
        </article>
      </div>

      <div className="guardian-section-heading">
        <div>
          <h2>My Linked Students</h2>
          <p>
            Student information authorized for your guardian account.
          </p>
        </div>

        <button
          type="button"
          className="guardian-outline-button"
          onClick={() => loadStudents(true)}
          disabled={refreshing}
        >
          {refreshing ? "Refreshing..." : "Refresh"}
        </button>
      </div>

      {students.length === 0 ? (
        <div className="guardian-empty-state">
          <div className="guardian-empty-icon">👨‍👩‍👧</div>
          <h3>No linked students yet</h3>
          <p>
            No student profiles are currently linked to your
            guardian account. Please contact the BEARILLY
            administration team for assistance.
          </p>
        </div>
      ) : (
        <div className="guardian-student-grid">
          {students.map((student) => (
            <article
              className="guardian-student-card"
              key={student.id}
            >
              <div className="guardian-student-card-top">
                <div className="guardian-student-avatar">
                  {(student.student_name || "S")
                    .charAt(0)
                    .toUpperCase()}
                </div>

                <span
                  className={
                    student.is_approved
                      ? "guardian-status approved"
                      : "guardian-status pending"
                  }
                >
                  {student.is_approved
                    ? "Approved"
                    : "Pending Approval"}
                </span>
              </div>

              <h3>{student.student_name || "Student"}</h3>

              <p className="guardian-registration">
                {student.registration_number}
              </p>

              <div className="guardian-student-information">
                <p>
                  <strong>School:</strong>{" "}
                  {student.school_name || "Not provided"}
                </p>

                <p>
                  <strong>Class:</strong>{" "}
                  {student.class_level || "Not provided"}
                </p>

                <p>
                  <strong>Category:</strong>{" "}
                  {student.competition_category_label ||
                    student.competition_category ||
                    "Not provided"}
                </p>

                <p>
                  <strong>Relationship:</strong>{" "}
                  {student.relationship_label ||
                    student.relationship ||
                    "Not provided"}
                </p>
              </div>

              <button
                type="button"
                className="guardian-primary-button"
                onClick={() => openStudent(student.student_id)}
              >
                View Student Details
              </button>
            </article>
          ))}
        </div>
      )}

      {detailLoading && (
        <div className="guardian-loading">
          Loading student details...
        </div>
      )}

      {selectedStudent && (
        <div className="guardian-detail-panel">
          <div className="guardian-section-heading">
            <div>
              <span className="guardian-eyebrow">
                STUDENT INFORMATION
              </span>
              <h2>{selectedStudent.student_name}</h2>
            </div>

            <button
              type="button"
              className="guardian-outline-button"
              onClick={() => setSelectedStudent(null)}
            >
              Close Details
            </button>
          </div>

          <div className="guardian-detail-grid">
            <div>
              <span>Registration Number</span>
              <strong>{selectedStudent.registration_number}</strong>
            </div>

            <div>
              <span>Date of Birth</span>
              <strong>
                {formatDate(selectedStudent.date_of_birth)}
              </strong>
            </div>

            <div>
              <span>School</span>
              <strong>{selectedStudent.school_name}</strong>
            </div>

            <div>
              <span>Class Level</span>
              <strong>{selectedStudent.class_level}</strong>
            </div>

            <div>
              <span>Competition Category</span>
              <strong>
                {selectedStudent.competition_category_label ||
                  selectedStudent.competition_category}
              </strong>
            </div>

            <div>
              <span>State</span>
              <strong>{selectedStudent.state || "Not provided"}</strong>
            </div>

            <div>
              <span>Country</span>
              <strong>{selectedStudent.country || "Not provided"}</strong>
            </div>

            <div>
              <span>School Approval</span>
              <strong>
                {selectedStudent.is_approved
                  ? "Approved"
                  : "Pending"}
              </strong>
            </div>

            <div>
              <span>Guardian Relationship</span>
              <strong>
                {selectedStudent.relationship_label ||
                  selectedStudent.relationship}
              </strong>
            </div>
          </div>
        </div>
      )}

      <div className="portal-page-actions">
        <button
          type="button"
          className="guardian-outline-button"
          onClick={onBack}
        >
          Back to Home
        </button>
      </div>
    </section>
  );
}
