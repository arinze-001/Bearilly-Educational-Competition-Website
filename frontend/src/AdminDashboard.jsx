import { useCallback, useEffect, useMemo, useState } from "react";
import {
  createAdminPrize,
  createAdminExam,
  createAdminQuestion,
  deleteAdminPrize,
  getAdminExams,
  getAdminPrizes,
  getAdminProducts,
  getAdminProductOrderRequests,
  getAdminQuestions,
  getAdminUsers,
  getAdminVideos,
  getAdminWinners,
  getPrivateVideoBlob,
  updateAdminProduct,
  updateAdminPrize,
  updateAdminProductOrderRequest,
  updateAdminUser,
  updateAdminVideo,
} from "./api.js";
import ProfilePictureSettings from "./ProfilePictureSettings.jsx";

const CATEGORIES = ["Primary", "Junior Secondary", "Senior Secondary"];
const TABS = [
  ["students", "Students"],
  ["exams", "Exams"],
  ["videos", "Video reviews"],
  ["products", "Products"],
  ["orders", "Product requests"],
  ["prizes", "Prizes"],
  ["winners", "Winners"],
];

function getList(data) {
  return Array.isArray(data) ? data : data?.results || [];
}

function PortalTable({ children }) {
  return (
    <div className="portal-table-wrap">
      <table className="portal-table">{children}</table>
    </div>
  );
}

export default function AdminDashboard({ user, onUserUpdate }) {
  const [activeTab, setActiveTab] = useState("students");
  const [users, setUsers] = useState([]);
  const [exams, setExams] = useState([]);
  const [questions, setQuestions] = useState([]);
  const [videos, setVideos] = useState([]);
  const [products, setProducts] = useState([]);
  const [productOrderRequests, setProductOrderRequests] = useState([]);
  const [prizes, setPrizes] = useState([]);
  const [winners, setWinners] = useState([]);
  const [videoDrafts, setVideoDrafts] = useState({});
  const [studentStages, setStudentStages] = useState({});
  const [orderStatusDrafts, setOrderStatusDrafts] = useState({});
  const [editingPrizeId, setEditingPrizeId] = useState(null);
  const [prizeForm, setPrizeForm] = useState({
    title: "",
    description: "",
    unlocked_at_stage: "1",
  });
  const [examForm, setExamForm] = useState({
    subject: "",
    academic_category: "Primary",
    duration_minutes: "30",
  });
  const [questionForm, setQuestionForm] = useState({
    exam: "",
    question_text: "",
    option_a: "",
    option_b: "",
    option_c: "",
    option_d: "",
    correct_option: "A",
  });
  const [saving, setSaving] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [videoPreview, setVideoPreview] = useState(null);

  const loadAdminData = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const [
        userData,
        examData,
        questionData,
        videoData,
        productData,
        orderData,
        prizeData,
        winnerData,
      ] = await Promise.all([
        getAdminUsers(),
        getAdminExams(),
        getAdminQuestions(),
        getAdminVideos(),
        getAdminProducts(),
        getAdminProductOrderRequests(),
        getAdminPrizes(),
        getAdminWinners(),
      ]);
      setUsers(getList(userData));
      setExams(getList(examData));
      setQuestions(getList(questionData));
      setVideos(getList(videoData));
      setProducts(getList(productData));
      setProductOrderRequests(getList(orderData));
      setPrizes(getList(prizeData));
      setWinners(getList(winnerData));
    } catch (loadError) {
      setError(loadError.message || "Unable to load admin data.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    let active = true;
    Promise.all([
      getAdminUsers(),
      getAdminExams(),
      getAdminQuestions(),
      getAdminVideos(),
      getAdminProducts(),
      getAdminProductOrderRequests(),
      getAdminPrizes(),
      getAdminWinners(),
    ])
      .then(
        ([
          userData,
          examData,
          questionData,
          videoData,
          productData,
          orderData,
          prizeData,
          winnerData,
        ]) => {
          if (!active) return;
          setUsers(getList(userData));
          setExams(getList(examData));
          setQuestions(getList(questionData));
          setVideos(getList(videoData));
          setProducts(getList(productData));
          setProductOrderRequests(getList(orderData));
          setPrizes(getList(prizeData));
          setWinners(getList(winnerData));
        }
      )
      .catch((loadError) => {
        if (active) {
          setError(loadError.message || "Unable to load admin data.");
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
      if (videoPreview?.url) URL.revokeObjectURL(videoPreview.url);
    },
    [videoPreview]
  );

  const students = useMemo(
    () => users.filter((account) => account.role === "student"),
    [users]
  );
  const studentById = useMemo(
    () => new Map(students.map((student) => [student.id, student])),
    [students]
  );

  function clearMessages() {
    setError("");
    setMessage("");
  }

  async function handleCreateExam(event) {
    event.preventDefault();
    clearMessages();
    setSaving(true);
    try {
      const exam = await createAdminExam({
        ...examForm,
        duration_minutes: Number(examForm.duration_minutes),
      });
      setExams((current) => [...current, exam]);
      setQuestionForm((current) => ({ ...current, exam: String(exam.id) }));
      setMessage("Exam created. Add questions before students take it.");
      setExamForm({
        subject: "",
        academic_category: "Primary",
        duration_minutes: "30",
      });
    } catch (saveError) {
      setError(saveError.message || "Unable to create the exam.");
    } finally {
      setSaving(false);
    }
  }

  async function handleCreateQuestion(event) {
    event.preventDefault();
    clearMessages();
    setSaving(true);
    try {
      const question = await createAdminQuestion({
        ...questionForm,
        exam: Number(questionForm.exam),
      });
      setQuestions((current) => [...current, question]);
      setQuestionForm((current) => ({
        ...current,
        question_text: "",
        option_a: "",
        option_b: "",
        option_c: "",
        option_d: "",
        correct_option: "A",
      }));
      setMessage("Question added to the exam.");
    } catch (saveError) {
      setError(saveError.message || "Unable to add the question.");
    } finally {
      setSaving(false);
    }
  }

  function getVideoDraft(video) {
    const draft = videoDrafts[video.id] || {};
    return {
      admin_score: draft.admin_score ?? video.admin_score ?? "",
      qualified_stage_3:
        draft.qualified_stage_3 ?? video.qualified_stage_3,
    };
  }

  function setVideoDraft(videoId, updates) {
    setVideoDrafts((current) => ({
      ...current,
      [videoId]: { ...current[videoId], ...updates },
    }));
  }

  async function handleVideoReview(video, decision) {
    clearMessages();
    const draft = getVideoDraft(video);
    const aiScore = video.ai_score === null ? "" : String(video.ai_score);
    const selectedScore = decision === "confirmed" ? aiScore : draft.admin_score;
    if (selectedScore === "" || Number(selectedScore) < 0 || Number(selectedScore) > 100) {
      setError("Enter an admin score from 0 to 100 before reviewing.");
      return;
    }
    setSaving(true);
    try {
      const updated = await updateAdminVideo(video.id, {
        review_status: decision,
        admin_score: Number(selectedScore),
        qualified_stage_3: draft.qualified_stage_3,
      });
      setVideos((current) =>
        current.map((item) => (item.id === updated.id ? updated : item))
      );
      setVideoDrafts((current) => ({
        ...current,
        [video.id]: {
          admin_score: updated.admin_score,
          qualified_stage_3: updated.qualified_stage_3,
        },
      }));
      setMessage(
        decision === "confirmed"
          ? "AI score confirmed."
          : "Admin score saved as an override."
      );
      await loadAdminData();
    } catch (saveError) {
      setError(saveError.message || "Unable to save the video review.");
    } finally {
      setSaving(false);
    }
  }

  async function handleQualifyVideo(video) {
    clearMessages();
    setSaving(true);
    try {
      const updated = await updateAdminVideo(video.id, {
        qualified_stage_3: true,
      });
      setVideos((current) =>
        current.map((item) => (item.id === updated.id ? updated : item))
      );
      setMessage("Stage 3 qualification saved.");
      await loadAdminData();
    } catch (saveError) {
      setError(saveError.message || "Unable to qualify this student.");
    } finally {
      setSaving(false);
    }
  }

  async function handleApproveProduct(product) {
    clearMessages();
    setSaving(true);
    try {
      const updated = await updateAdminProduct(product.id, {
        approval_status: "approved",
      });
      setProducts((current) =>
        current.map((item) => (item.id === updated.id ? updated : item))
      );
      setMessage(`“${updated.title}” approved.`);
      await loadAdminData();
    } catch (saveError) {
      setError(saveError.message || "Unable to approve this product.");
    } finally {
      setSaving(false);
    }
  }

  async function handleSavePrize(event) {
    event.preventDefault();
    clearMessages();
    setSaving(true);
    try {
      const data = {
        ...prizeForm,
        unlocked_at_stage: Number(prizeForm.unlocked_at_stage),
      };
      const saved = editingPrizeId
        ? await updateAdminPrize(editingPrizeId, data)
        : await createAdminPrize(data);
      setPrizes((current) =>
        editingPrizeId
          ? current.map((prize) => (prize.id === saved.id ? saved : prize))
          : [...current, saved]
      );
      setEditingPrizeId(null);
      setPrizeForm({ title: "", description: "", unlocked_at_stage: "1" });
      setMessage(editingPrizeId ? "Prize updated." : "Prize created.");
    } catch (saveError) {
      setError(saveError.message || "Unable to save the prize.");
    } finally {
      setSaving(false);
    }
  }

  function handleEditPrize(prize) {
    setEditingPrizeId(prize.id);
    setPrizeForm({
      title: prize.title,
      description: prize.description || "",
      unlocked_at_stage: String(prize.unlocked_at_stage),
    });
  }

  async function handleDeletePrize(prize) {
    if (!window.confirm(`Delete the prize “${prize.title}”?`)) return;
    clearMessages();
    setSaving(true);
    try {
      await deleteAdminPrize(prize.id);
      setPrizes((current) => current.filter((item) => item.id !== prize.id));
      setMessage(`Deleted “${prize.title}”.`);
    } catch (deleteError) {
      setError(deleteError.message || "Unable to delete the prize.");
    } finally {
      setSaving(false);
    }
  }

  async function handleOrderStatusUpdate(order) {
    clearMessages();
    setSaving(true);
    try {
      const status = orderStatusDrafts[order.id] ?? order.status;
      const updated = await updateAdminProductOrderRequest(order.id, {
        status,
      });
      setProductOrderRequests((current) =>
        current.map((item) => (item.id === updated.id ? updated : item))
      );
      setMessage("Purchase request status updated.");
    } catch (updateError) {
      setError(updateError.message || "Unable to update the request.");
    } finally {
      setSaving(false);
    }
  }

  async function handleStudentStageUpdate(student) {
    clearMessages();
    const stage = Number(studentStages[student.id] ?? student.current_stage);
    setSaving(true);
    try {
      const updated = await updateAdminUser(student.id, {
        current_stage: stage,
      });
      setUsers((current) =>
        current.map((account) =>
          account.id === updated.id ? updated : account
        )
      );
      setMessage(`Updated ${student.username} to Stage ${stage}.`);
    } catch (saveError) {
      setError(saveError.message || "Unable to update the student stage.");
    } finally {
      setSaving(false);
    }
  }

  async function handleViewVideo(video) {
    clearMessages();
    if (video.video_url_or_file?.startsWith("https://")) {
      window.open(video.video_url_or_file, "_blank", "noopener,noreferrer");
      return;
    }
    try {
      const blob = await getPrivateVideoBlob(video.id);
      setVideoPreview({
        id: video.id,
        url: URL.createObjectURL(blob),
      });
    } catch (viewError) {
      setError(viewError.message || "Unable to open the private video.");
    }
  }

  return (
    <section className="portal-page">
      <div className="portal-page-heading">
        <div>
          <span className="eyebrow">BEARILLY ADMIN</span>
          <h1>Competition dashboard</h1>
          <p>Manage students, exams, reviews, products, and top scores.</p>
        </div>
        <button
          type="button"
          className="button button-outline"
          onClick={() => void loadAdminData()}
          disabled={loading}
        >
          Refresh
        </button>
      </div>

      <ProfilePictureSettings user={user} onUpdated={onUserUpdate} />

      {error && <div className="alert alert-error">{error}</div>}
      {message && <div className="alert alert-success">{message}</div>}

      <div className="portal-tabs" role="tablist" aria-label="Admin sections">
        {TABS.map(([key, title]) => (
          <button
            type="button"
            role="tab"
            aria-selected={activeTab === key}
            className={activeTab === key ? "active" : ""}
            key={key}
            onClick={() => setActiveTab(key)}
          >
            {title}
          </button>
        ))}
      </div>

      {loading ? (
        <div className="portal-card portal-loading">Loading admin data…</div>
      ) : (
        <>
          {activeTab === "students" && (
            <section className="portal-card">
              <h2>Student accounts ({students.length})</h2>
              {students.length ? (
                <PortalTable>
                  <thead>
                    <tr>
                      <th>Student</th>
                      <th>Competition ID</th>
                      <th>Class</th>
                      <th>Category</th>
                      <th>Stage</th>
                      <th>Grand finale</th>
                    </tr>
                  </thead>
                  <tbody>
                    {students.map((student) => (
                      <tr key={student.id}>
                        <td>
                          {`${student.first_name || ""} ${student.last_name || ""}`.trim() ||
                            student.username}
                          <small>{student.email}</small>
                        </td>
                        <td>{student.competition_id}</td>
                        <td>{student.student_class || "—"}</td>
                        <td>{student.academic_category || "—"}</td>
                        <td>
                          <div className="portal-inline-edit">
                            <select
                              aria-label={`Stage for ${student.username}`}
                              value={
                                studentStages[student.id] ??
                                student.current_stage
                              }
                              onChange={(event) =>
                                setStudentStages((current) => ({
                                  ...current,
                                  [student.id]: event.target.value,
                                }))
                              }
                            >
                              {(student.qualified_for_finale
                                ? [1, 2, 3, 4]
                                : [1, 2, 3]
                              ).map((stage) => (
                                <option key={stage} value={stage}>
                                  Stage {stage}
                                </option>
                              ))}
                            </select>
                            <button
                              type="button"
                              className="button button-outline"
                              onClick={() =>
                                void handleStudentStageUpdate(student)
                              }
                              disabled={
                                saving ||
                                Number(
                                  studentStages[student.id] ??
                                    student.current_stage
                                ) === student.current_stage
                              }
                            >
                              Save
                            </button>
                          </div>
                        </td>
                        <td>
                          <span
                            className={`portal-status ${
                              student.qualified_for_finale ? "complete" : ""
                            }`}
                          >
                            {student.qualified_for_finale
                              ? "Qualified"
                              : "Not yet"}
                          </span>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </PortalTable>
              ) : (
                <p>No student accounts yet.</p>
              )}
            </section>
          )}

          {activeTab === "exams" && (
            <div className="portal-admin-columns">
              <section className="portal-card">
                <h2>Create an exam</h2>
                <form className="portal-form" onSubmit={handleCreateExam}>
                  <label>
                    Subject
                    <input
                      required
                      value={examForm.subject}
                      onChange={(event) =>
                        setExamForm({ ...examForm, subject: event.target.value })
                      }
                    />
                  </label>
                  <label>
                    Academic category
                    <select
                      value={examForm.academic_category}
                      onChange={(event) =>
                        setExamForm({
                          ...examForm,
                          academic_category: event.target.value,
                        })
                      }
                    >
                      {CATEGORIES.map((category) => (
                        <option key={category}>{category}</option>
                      ))}
                    </select>
                  </label>
                  <label>
                    Duration (minutes)
                    <input
                      type="number"
                      min="1"
                      required
                      value={examForm.duration_minutes}
                      onChange={(event) =>
                        setExamForm({
                          ...examForm,
                          duration_minutes: event.target.value,
                        })
                      }
                    />
                  </label>
                  <button className="button button-primary" disabled={saving}>
                    {saving ? "Saving…" : "Create exam"}
                  </button>
                </form>

                <h3>Existing exams</h3>
                {exams.length ? (
                  <ul className="portal-plain-list">
                    {exams.map((exam) => (
                      <li key={exam.id}>
                        <strong>{exam.subject}</strong>
                        <span>
                          {exam.academic_category} · {exam.duration_minutes} min
                        </span>
                      </li>
                    ))}
                  </ul>
                ) : (
                  <p>No exams created yet.</p>
                )}
              </section>

              <section className="portal-card">
                <h2>Add exam questions</h2>
                <form className="portal-form" onSubmit={handleCreateQuestion}>
                  <label>
                    Exam
                    <select
                      required
                      value={questionForm.exam}
                      onChange={(event) =>
                        setQuestionForm({
                          ...questionForm,
                          exam: event.target.value,
                        })
                      }
                    >
                      <option value="">Choose an exam</option>
                      {exams.map((exam) => (
                        <option key={exam.id} value={exam.id}>
                          {exam.subject} · {exam.academic_category}
                        </option>
                      ))}
                    </select>
                  </label>
                  <label>
                    Question
                    <textarea
                      required
                      rows="3"
                      value={questionForm.question_text}
                      onChange={(event) =>
                        setQuestionForm({
                          ...questionForm,
                          question_text: event.target.value,
                        })
                      }
                    />
                  </label>
                  {["a", "b", "c", "d"].map((letter) => (
                    <label key={letter}>
                      Option {letter.toUpperCase()}
                      <input
                        required
                        value={questionForm[`option_${letter}`]}
                        onChange={(event) =>
                          setQuestionForm({
                            ...questionForm,
                            [`option_${letter}`]: event.target.value,
                          })
                        }
                      />
                    </label>
                  ))}
                  <label>
                    Correct option
                    <select
                      value={questionForm.correct_option}
                      onChange={(event) =>
                        setQuestionForm({
                          ...questionForm,
                          correct_option: event.target.value,
                        })
                      }
                    >
                      {["A", "B", "C", "D"].map((letter) => (
                        <option key={letter}>{letter}</option>
                      ))}
                    </select>
                  </label>
                  <button
                    className="button button-primary"
                    disabled={saving || exams.length === 0}
                  >
                    {saving ? "Saving…" : "Add question"}
                  </button>
                </form>
                <p className="portal-muted">
                  {questions.length} question{questions.length === 1 ? "" : "s"}{" "}
                  saved across all exams.
                </p>
              </section>
            </div>
          )}

          {activeTab === "videos" && (
            <section className="portal-card">
              <h2>Stage 2 video reviews ({videos.length})</h2>
              {videos.length ? (
                <div className="portal-review-list">
                  {videos.map((video) => {
                    const student = studentById.get(video.student);
                    const draft = getVideoDraft(video);
                    return (
                      <article className="portal-review-card" key={video.id}>
                        <div className="portal-review-heading">
                          <div>
                            <h3>
                              {student
                                ? `${student.first_name || ""} ${student.last_name || ""}`.trim() ||
                                  student.username
                                : `Student #${video.student}`}
                            </h3>
                            <p>
                              Submission #{video.id} · {video.review_status}
                            </p>
                          </div>
                          <button
                            type="button"
                            className="button button-outline"
                            onClick={() => void handleViewVideo(video)}
                          >
                            View video
                          </button>
                        </div>
                        <p className="portal-review-pitch">
                          {video.pitch_transcript}
                        </p>
                        <div className="portal-score-summary">
                          <span>AI score: {video.ai_score ?? "Pending"}/100</span>
                          <span>Admin score: {video.admin_score ?? "Not set"}</span>
                        </div>
                        {video.ai_feedback && (
                          <p className="portal-muted">{video.ai_feedback}</p>
                        )}
                        <div className="portal-review-controls">
                          <label>
                            Admin score
                            <input
                              type="number"
                              min="0"
                              max="100"
                              step="0.01"
                              value={draft.admin_score}
                              onChange={(event) =>
                                setVideoDraft(video.id, {
                                  admin_score: event.target.value,
                                })
                              }
                            />
                          </label>
                          <button
                            type="button"
                            className="button button-outline"
                            onClick={() =>
                              void handleVideoReview(video, "confirmed")
                            }
                            disabled={saving || video.ai_score === null}
                          >
                            Confirm AI score
                          </button>
                          <button
                            type="button"
                            className="button button-primary"
                            onClick={() =>
                              void handleVideoReview(video, "overridden")
                            }
                            disabled={saving}
                          >
                            Override score
                          </button>
                          <button
                            type="button"
                            className="button button-gold"
                            onClick={() => void handleQualifyVideo(video)}
                            disabled={saving || video.qualified_stage_3}
                          >
                            {video.qualified_stage_3
                              ? "Stage 3 qualified"
                              : "Qualify for Stage 3"}
                          </button>
                        </div>
                      </article>
                    );
                  })}
                </div>
              ) : (
                <p>No video submissions to review.</p>
              )}
            </section>
          )}

          {activeTab === "products" && (
            <section className="portal-card">
              <h2>Stage 3 product approvals ({products.length})</h2>
              {products.length ? (
                <PortalTable>
                  <thead>
                    <tr>
                      <th>Product</th>
                      <th>Student</th>
                      <th>Template</th>
                      <th>Status</th>
                      <th>Support</th>
                      <th>Action</th>
                    </tr>
                  </thead>
                  <tbody>
                    {products.map((product) => {
                      const student = studentById.get(product.student);
                      return (
                        <tr key={product.id}>
                          <td>
                            <strong>{product.title}</strong>
                            <small>{product.description}</small>
                          </td>
                          <td>
                            {student
                              ? `${student.first_name || ""} ${student.last_name || ""}`.trim() ||
                                student.username
                              : `#${product.student}`}
                          </td>
                          <td>{product.template_type}</td>
                          <td>{product.approval_status}</td>
                          <td>{product.support_count}</td>
                          <td>
                            {product.approval_status === "pending" ? (
                              <button
                                type="button"
                                className="button button-primary"
                                onClick={() => void handleApproveProduct(product)}
                                disabled={saving}
                              >
                                Approve
                              </button>
                            ) : (
                              <span className="portal-status complete">
                                Approved
                              </span>
                            )}
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </PortalTable>
              ) : (
                <p>No student products have been submitted.</p>
              )}
            </section>
          )}

          {activeTab === "orders" && (
            <section className="portal-card">
              <h2>Product purchase requests ({productOrderRequests.length})</h2>
              <p>
                These are no-payment requests for follow-up, not completed
                sales. Update the status after contacting the student.
              </p>
              {productOrderRequests.length ? (
                <PortalTable>
                  <thead>
                    <tr>
                      <th>Product</th>
                      <th>Student</th>
                      <th>Requested</th>
                      <th>Status</th>
                      <th>Action</th>
                    </tr>
                  </thead>
                  <tbody>
                    {productOrderRequests.map((order) => {
                      const student = studentById.get(order.student);
                      const selectedStatus =
                        orderStatusDrafts[order.id] ?? order.status;
                      return (
                        <tr key={order.id}>
                          <td>{order.product_title}</td>
                          <td>
                            {student
                              ? `${student.first_name || ""} ${student.last_name || ""}`.trim() ||
                                student.username
                              : `Student #${order.student}`}
                            {student?.email && <small>{student.email}</small>}
                          </td>
                          <td>
                            {new Date(order.created_at).toLocaleDateString()}
                          </td>
                          <td>
                            <select
                              aria-label={`Status for request ${order.id}`}
                              value={selectedStatus}
                              onChange={(event) =>
                                setOrderStatusDrafts((current) => ({
                                  ...current,
                                  [order.id]: event.target.value,
                                }))
                              }
                            >
                              <option value="pending">Pending</option>
                              <option value="contacted">Contacted</option>
                              <option value="declined">Declined</option>
                            </select>
                          </td>
                          <td>
                            <button
                              type="button"
                              className="button button-outline"
                              onClick={() =>
                                void handleOrderStatusUpdate(order)
                              }
                              disabled={
                                saving || selectedStatus === order.status
                              }
                            >
                              Save
                            </button>
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </PortalTable>
              ) : (
                <p>No product purchase requests yet.</p>
              )}
            </section>
          )}

          {activeTab === "prizes" && (
            <div className="portal-admin-columns">
              <section className="portal-card">
                <h2>{editingPrizeId ? "Edit prize" : "Create a prize"}</h2>
                <form className="portal-form" onSubmit={handleSavePrize}>
                  <label>
                    Prize title
                    <input
                      required
                      maxLength="200"
                      value={prizeForm.title}
                      onChange={(event) =>
                        setPrizeForm({
                          ...prizeForm,
                          title: event.target.value,
                        })
                      }
                    />
                  </label>
                  <label>
                    Description
                    <textarea
                      rows="4"
                      value={prizeForm.description}
                      onChange={(event) =>
                        setPrizeForm({
                          ...prizeForm,
                          description: event.target.value,
                        })
                      }
                    />
                  </label>
                  <label>
                    Unlock after stage
                    <select
                      value={prizeForm.unlocked_at_stage}
                      onChange={(event) =>
                        setPrizeForm({
                          ...prizeForm,
                          unlocked_at_stage: event.target.value,
                        })
                      }
                    >
                      {[1, 2, 3, 4].map((stage) => (
                        <option key={stage} value={stage}>
                          Stage {stage}
                        </option>
                      ))}
                    </select>
                  </label>
                  <button
                    type="submit"
                    className="button button-primary"
                    disabled={saving}
                  >
                    {saving
                      ? "Saving…"
                      : editingPrizeId
                        ? "Save changes"
                        : "Create prize"}
                  </button>
                  {editingPrizeId && (
                    <button
                      type="button"
                      className="button button-outline"
                      onClick={() => {
                        setEditingPrizeId(null);
                        setPrizeForm({
                          title: "",
                          description: "",
                          unlocked_at_stage: "1",
                        });
                      }}
                    >
                      Cancel edit
                    </button>
                  )}
                </form>
              </section>

              <section className="portal-card">
                <h2>Prize catalogue ({prizes.length})</h2>
                {prizes.length ? (
                  <ul className="portal-plain-list">
                    {prizes.map((prize) => (
                      <li key={prize.id}>
                        <div>
                          <strong>{prize.title}</strong>
                          <span>
                            Unlock after Stage {prize.unlocked_at_stage} ·{" "}
                            {prize.claimed_by?.length || 0} claimed
                          </span>
                        </div>
                        <div className="portal-inline-edit">
                          <button
                            type="button"
                            className="button button-outline"
                            onClick={() => handleEditPrize(prize)}
                          >
                            Edit
                          </button>
                          <button
                            type="button"
                            className="button button-outline"
                            onClick={() => void handleDeletePrize(prize)}
                            disabled={saving}
                          >
                            Delete
                          </button>
                        </div>
                      </li>
                    ))}
                  </ul>
                ) : (
                  <p>No prizes have been created yet.</p>
                )}
              </section>
            </div>
          )}

          {activeTab === "winners" && (
            <section className="portal-card">
              <h2>Top exam scores</h2>
              <p>
                Co-winners are shown when students tie for the highest passing
                score in an exam. Scores are ranked separately for each exam.
              </p>
              {winners.length ? (
                <PortalTable>
                  <thead>
                    <tr>
                      <th>Exam</th>
                      <th>Category</th>
                      <th>Student</th>
                      <th>Competition ID</th>
                      <th>Score</th>
                    </tr>
                  </thead>
                  <tbody>
                    {winners.map((winner) => (
                      <tr key={winner.attempt_id}>
                        <td>{winner.subject}</td>
                        <td>{winner.academic_category}</td>
                        <td>{winner.student_name}</td>
                        <td>{winner.competition_id}</td>
                        <td>
                          <strong>{winner.score}%</strong>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </PortalTable>
              ) : (
                <p>There are no passed exam attempts yet.</p>
              )}
            </section>
          )}
        </>
      )}

      {videoPreview && (
        <div className="portal-modal-backdrop">
          <section className="portal-modal portal-video-modal" role="dialog" aria-modal="true">
            <div className="portal-modal-heading">
              <h2>Private video #{videoPreview.id}</h2>
              <button
                type="button"
                className="button button-outline"
                onClick={() => setVideoPreview(null)}
              >
                Close
              </button>
            </div>
            <video controls src={videoPreview.url}>
              Your browser does not support video playback.
            </video>
          </section>
        </div>
      )}
    </section>
  );
}
