
import { useCallback, useEffect, useMemo, useState } from "react";
import StudentCertificateCentre from "./StudentCertificateCentre.jsx";
import {
  claimPrize,
  getExaminationAttempts,
  getExaminations,
  getMyProducts,
  getMyProductOrderRequests,
  getNotifications,
  getPrizes,
  getVideoSubmissions,
  markNotificationRead,
} from "./api.js";
import ProfilePictureSettings from "./ProfilePictureSettings.jsx";
import BearMascot from "./BearMascot.jsx";

const STAGES = [
  { number: 1, title: "Stage 1", detail: "Online exam" },
  { number: 2, title: "Stage 2", detail: "Video pitch" },
  { number: 3, title: "Stage 3", detail: "Young Creators Studio" },
  { number: 4, title: "Stage 4", detail: "Grand finale" },
];

function getList(data) {
  return Array.isArray(data) ? data : data?.results || [];
}

function normalizeCategory(value) {
  return String(value ?? "")
    .split("(")[0]
    .trim()
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, " ")
    .trim();
}

function matchesStudentCategory(
  exam,
  user,
  studentDetails,
  competitionCategories
) {
  const studentCategoryValue =
    studentDetails?.competition_category ??
    user?.competition_category;

  const categoryOption = competitionCategories.find(
    (category) =>
      String(category.value) === String(studentCategoryValue)
  );

  const studentCategoryIds = [
    studentDetails?.competition_category,
    user?.competition_category,
  ].filter(
    (value) =>
      value !== null &&
      value !== undefined &&
      String(value).trim() !== "" &&
      !Number.isNaN(Number(value))
  );

  const examCategoryId = exam.competition_category;

  const idMatches =
    examCategoryId !== null &&
    examCategoryId !== undefined &&
    studentCategoryIds.some(
      (value) => Number(value) === Number(examCategoryId)
    );

  const examCategoryName = normalizeCategory(exam.category_name);

  const studentCategoryNames = [
    categoryOption?.label,
    studentDetails?.academic_category,
    studentDetails?.category_name,
    user?.academic_category,
    user?.academic_category_display,
    user?.competition_category_name,
    user?.category_name,
  ]
    .map(normalizeCategory)
    .filter(Boolean);

  const nameMatches =
    examCategoryName &&
    studentCategoryNames.includes(examCategoryName);

  return Boolean(idMatches || nameMatches);
}

function getAttemptResult(attempt) {
  if (!attempt) return null;

  const marks = attempt.marks_obtained ?? attempt.score;
  const totalMarks = attempt.total_marks;

  let percentage = attempt.percentage;

  if (
    (percentage === null || percentage === undefined) &&
    marks !== null &&
    marks !== undefined &&
    totalMarks !== null &&
    Number(totalMarks) > 0
  ) {
    percentage = (Number(marks) / Number(totalMarks)) * 100;
  }

  const passed = attempt.is_passed ?? attempt.passed;

  return {
    marks,
    totalMarks,
    percentage:
      percentage !== null && percentage !== undefined
        ? Number(percentage)
        : null,
    passed,
    status: attempt.status,
  };
}

function DashboardCard({ title, children, className = "" }) {
  return (
    <article className={`portal-card dashboard-section ${className}`}>
      <h2>{title}</h2>
      {children}
    </article>
  );
}

function OverviewCard({ label, value, description }) {
  return (
    <article className="student-overview-card">
      <span className="overview-label">{label}</span>
      <strong className="overview-value">{value}</strong>
      <span className="overview-description">{description}</span>
    </article>
  );
}

function DashboardSection({ eyebrow, title, description, children }) {
  return (
    <section className="student-dashboard-section">
      <div className="student-dashboard-section-heading">
        <div>
          <span className="eyebrow">{eyebrow}</span>
          <h2>{title}</h2>
          {description && <p>{description}</p>}
        </div>
      </div>
      <div className="student-dashboard-section-grid">
        {children}
      </div>
    </section>
  );
}

export default function StudentDashboard({
  user,
  onNavigate,
  onUserUpdate,
  studentDetails,
  registrations = [],
  competitionCategories = [],
}) {
  const [exams, setExams] = useState([]);
  const [attempts, setAttempts] = useState([]);
  const [prizes, setPrizes] = useState([]);
  const [videos, setVideos] = useState([]);
  const [products, setProducts] = useState([]);
  const [productOrderRequests, setProductOrderRequests] = useState([]);
  const [notifications, setNotifications] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [actionMessage, setActionMessage] = useState("");
  const [claimingPrize, setClaimingPrize] = useState(null);
  const [readingNotification, setReadingNotification] = useState(null);

  // Each dashboard section loads independently.
  // A failed optional endpoint cannot block examination results.
  const loadDashboard = useCallback(async () => {
    setLoading(true);
    setError("");

    const results = await Promise.allSettled([
      getExaminations(),
      getExaminationAttempts(),
      getPrizes(),
      getVideoSubmissions(),
      getMyProducts(),
      getMyProductOrderRequests(),
      getNotifications(),
    ]);

    const [
      examResult,
      attemptResult,
      prizeResult,
      videoResult,
      productResult,
      orderRequestResult,
      notificationResult,
    ] = results;

    const getSuccessfulData = (result) =>
      result.status === "fulfilled" ? result.value : [];

    setExams(getList(getSuccessfulData(examResult)));
    setAttempts(getList(getSuccessfulData(attemptResult)));
    setPrizes(getList(getSuccessfulData(prizeResult)));

    setVideos(
      getList(getSuccessfulData(videoResult)).sort(
        (left, right) => right.id - left.id
      )
    );

    setProducts(getList(getSuccessfulData(productResult)));

    setProductOrderRequests(
      getList(getSuccessfulData(orderRequestResult))
    );

    setNotifications(
      getList(getSuccessfulData(notificationResult))
    );

    // Only failures in the two essential examination requests
    // produce a main dashboard loading error.
    const coreErrors = [examResult, attemptResult]
      .filter((result) => result.status === "rejected")
      .map(
        (result) =>
          result.reason?.message ||
          "Unable to load examination information."
      );

    if (coreErrors.length > 0) {
      setError(coreErrors.join(" "));
    }

    setLoading(false);
  }, []);

  useEffect(() => {
    void loadDashboard();
  }, [loadDashboard]);

  const matchingExams = useMemo(
    () =>
      exams.filter((exam) =>
        matchesStudentCategory(
          exam,
          user,
          studentDetails,
          competitionCategories
        )
      ),
    [exams, user, studentDetails, competitionCategories]
  );

  const attemptsByExam = useMemo(() => {
    const result = new Map();

    attempts.forEach((attempt) => {
      const examinationId = Number(
        attempt.examination ?? attempt.exam
      );

      if (
        Number.isFinite(examinationId) &&
        !result.has(examinationId)
      ) {
        result.set(examinationId, attempt);
      }
    });

    return result;
  }, [attempts]);

  const stage = Number(user?.current_stage || 1);

  const unreadNotifications = notifications.filter(
    (notification) => !notification.is_read
  ).length;

  const totalCommunitySupports = products.reduce(
    (total, product) => total + Number(product.support_count || 0),
    0
  );

  const nextAction = useMemo(() => {
    if (stage <= 1) {
      const availableExam = matchingExams.some(
        (exam) => !attemptsByExam.has(Number(exam.id))
      );

      return {
        title: availableExam
          ? "Your next step: Complete your online exam"
          : "Your Stage 1 activities",
        description: availableExam
          ? "Your online examination is the first step. Complete it to progress through the competition."
          : matchingExams.length
            ? "You have completed the available exam attempts. Check your exam area for updates."
            : "No examination is currently available for your academic category. Check back for updates.",
        button: "Open examination area",
        destination: "exams",
      };
    }

    if (stage === 2) {
      return {
        title: "Your next step: Share your video pitch",
        description:
          "Present your idea through a video submission and follow its review status and feedback.",
        button: videos.length
          ? "View video submissions"
          : "Submit your video pitch",
        destination: "videos",
      };
    }

    if (stage === 3) {
      return {
        title: "Your next step: Build in Young Creators Studio",
        description:
          "Develop your idea, submit your product, and explore opportunities to receive community support.",
        button: "Open Creators Studio",
        destination: "creators",
      };
    }

    return {
      title: user?.qualified_for_finale
        ? "You're qualified for the grand finale!"
        : "Your competition journey is at the grand finale stage",
      description: user?.qualified_for_finale
        ? "Congratulations! Keep checking your dashboard for confirmed event information."
        : "Your qualification status and any further updates will appear in the grand finale section.",
      button: null,
      destination: null,
    };
  }, [
    stage,
    matchingExams,
    attemptsByExam,
    videos.length,
    user?.qualified_for_finale,
  ]);

  async function handlePrizeClaim(prize) {
    setClaimingPrize(prize.id);
    setError("");
    setActionMessage("");

    try {
      await claimPrize(prize.id);
      setActionMessage(`${prize.title} claimed successfully.`);
      await loadDashboard();
    } catch (claimError) {
      setError(claimError.message || "Unable to claim this prize.");
    } finally {
      setClaimingPrize(null);
    }
  }

  async function handleNotificationRead(notification) {
    setReadingNotification(notification.id);
    setError("");

    try {
      const updated = await markNotificationRead(notification.id);

      setNotifications((current) =>
        current.map((item) =>
          item.id === updated.id ? updated : item
        )
      );
    } catch (readError) {
      setError(readError.message || "Unable to update this notification.");
    } finally {
      setReadingNotification(null);
    }
  }

  async function refreshProfile() {
    if (onUserUpdate) await onUserUpdate();
    await loadDashboard();
  }

  return (
    <section className="portal-page student-dashboard">
      <div className="portal-page-heading">
        <div className="portal-heading-main">
          <div className="portal-heading-mascot" aria-hidden="true">
            <BearMascot />
          </div>

          <div className="portal-heading-copy">
            <span className="eyebrow">YOUR BEARILLY DASHBOARD</span>
            <h1>Welcome{user?.first_name ? `, ${user.first_name}` : ""}!</h1>
            <p>One step at a time - your next adventure is right here.</p>
          </div>
        </div>

        <div className="competition-id">
          <span>Your competition ID</span>
          <strong>{user?.competition_id || "Loading..."}</strong>
        </div>
      </div>

      <ProfilePictureSettings user={user} onUpdated={onUserUpdate} />
      <StudentCertificateCentre />

      {error && <div className="alert alert-error">{error}</div>}

      {actionMessage && (
        <div className="alert alert-success">{actionMessage}</div>
      )}

      {loading ? (
        <div className="portal-card portal-loading">
          Loading your learning command centre...
        </div>
      ) : (
        <section
          className="student-command-centre"
          aria-label="Learning overview"
        >
          <div className="student-progress-heading">
            <div>
              <span className="eyebrow">YOUR LEARNING OVERVIEW</span>
              <h2>Your competition at a glance</h2>
            </div>
          </div>

          <div className="student-overview-grid">
            <OverviewCard
              label="Exams attempted"
              value={attempts.length}
              description="Recorded examination attempts"
            />
            <OverviewCard
              label="Video submissions"
              value={videos.length}
              description="Your submitted video pitches"
            />
            <OverviewCard
              label="Creator products"
              value={products.length}
              description="Products in your studio"
            />
            <OverviewCard
              label="Unread notifications"
              value={unreadNotifications}
              description="Updates waiting for you"
            />
          </div>

          <div className="student-next-action">
            <div>
              <span className="eyebrow">RECOMMENDED NEXT STEP</span>
              <h2>{nextAction.title}</h2>
              <p>{nextAction.description}</p>
            </div>

            {nextAction.destination && (
              <button
                type="button"
                className="button button-primary"
                onClick={() => onNavigate(nextAction.destination)}
              >
                {nextAction.button}
              </button>
            )}
          </div>
        </section>
      )}

      <DashboardSection
        eyebrow="YOUR LEARNING SPACE"
        title="My Learning"
        description="Access your examinations, video activities and assessment information."
      >
        <DashboardCard title="Stage 1 - Examinations">
          {loading ? (
            <p>Loading examination information...</p>
          ) : matchingExams.length ? (
            matchingExams.map((exam) => {
              const attempt = attemptsByExam.get(Number(exam.id));
              const result = getAttemptResult(attempt);

              return (
                <div className="dashboard-exam-entry" key={exam.id}>
                  <strong>{exam.title || exam.subject || "Examination"}</strong>

                  <span>
                    {exam.total_questions ??
                      exam.questions?.length ??
                      "—"}{" "}
                    questions · {exam.duration_minutes} min
                  </span>

                  {result && (
                    <span>
                      Result:{" "}
                      {result.percentage !== null
                        ? `${result.percentage.toFixed(2)}%`
                        : "Awaiting result"}
                      {" - "}
                      {result.passed === true
                        ? "Passed"
                        : result.passed === false
                          ? "Not passed"
                          : "Under review"}
                      {result.marks !== null &&
                        result.marks !== undefined &&
                        result.totalMarks !== null &&
                        result.totalMarks !== undefined && (
                          <> ({result.marks}/{result.totalMarks} marks)</>
                        )}
                    </span>
                  )}

                  <button
                    type="button"
                    className="button button-primary"
                    onClick={() => onNavigate("examinations")}
                    disabled={Boolean(attempt)}
                  >
                    {attempt ? "Exam completed" : "Go to exam"}
                  </button>
                </div>
              );
            })
          ) : (
            <p>No exam is available for your academic category yet.</p>
          )}
        </DashboardCard>

        <DashboardCard title="Stage 2 - Video Submissions">
          {loading ? (
            <p>Loading video submissions...</p>
          ) : stage >= 2 ? (
            <>
              <p>
                {videos.length
                  ? `${videos.length} submission${videos.length === 1 ? "" : "s"} · latest status: ${videos[0].review_status}`
                  : "Share your idea and receive an AI evaluation plus admin review."}
              </p>

              {videos[0]?.ai_score !== null &&
                videos[0]?.ai_score !== undefined && (
                  <p>
                    Latest AI score:{" "}
                    <strong>{videos[0].ai_score}/100</strong>
                  </p>
                )}

              <button
                type="button"
                className="button button-primary"
                onClick={() => onNavigate("video-submissions")}
              >
                {videos.length ? "View pitch feedback" : "Submit your pitch"}
              </button>
            </>
          ) : (
            <div className="student-locked-content">
              <span className="portal-status">Locked</span>
              <p>Pass Stage 1 to unlock your video pitch.</p>
            </div>
          )}
        </DashboardCard>

        <DashboardCard title="Results & Assessment">
          <p>
            Review your examination attempts, video pitch feedback and
            assessment progress in their respective workspaces.
          </p>
          <div className="student-dashboard-quick-links">
            <button
              type="button"
              className="button button-outline"
              onClick={() => onNavigate("examinations")}
            >
              Examination results
            </button>
            <button
              type="button"
              className="button button-outline"
              onClick={() => onNavigate("video-submissions")}
              disabled={stage < 2}
            >
              Video assessment
            </button>
          </div>
          <p className="portal-muted">
            Assessment details appear when they have been recorded and
            reviewed.
          </p>
        </DashboardCard>
      </DashboardSection>

      <DashboardSection
        eyebrow="YOUR IDEAS AND PROJECTS"
        title="My Creations"
        description="Develop your ideas, manage your products and follow community interest."
      >
        <DashboardCard title="Young Creators Studio">
          <p>
            {stage >= 3
              ? `${products.length} product${products.length === 1 ? "" : "s"} submitted. Build something that helps your community.`
              : "Qualify through your Stage 2 review to unlock product templates and the community catalogue."}
          </p>

          <button
            type="button"
            className="button button-primary"
            onClick={() => onNavigate("young-creators")}
          >
            {stage >= 3 ? "Open Creators Studio" : "Explore the catalogue"}
          </button>
        </DashboardCard>

        <DashboardCard title="My Products & Order Requests">
          <div className="student-creation-stats">
            <div>
              <strong>{products.length}</strong>
              <span>Products</span>
            </div>
            <div>
              <strong>{totalCommunitySupports}</strong>
              <span>Community supports</span>
            </div>
            <div>
              <strong>{productOrderRequests.length}</strong>
              <span>Purchase requests</span>
            </div>
          </div>

          <p>
            Follow interest in your creations and review purchase requests.
            Requests are for follow-up only; no online payment is taken.
          </p>

          <button
            type="button"
            className="button button-outline"
            onClick={() => onNavigate("young-creators")}
          >
            View my creations
          </button>
        </DashboardCard>
      </DashboardSection>

      <DashboardSection
        eyebrow="YOUR COMPETITION JOURNEY"
        title="My Competition"
        description="Track your progress, check your awards and stay up to date."
      >
        <div className="student-dashboard-wide-card">
          <section className="portal-card stage-tracker" aria-label="Stage tracker">
            <div className="stage-tracker-heading">
              <div>
                <h2>Your stage tracker</h2>
                <p>You are currently at Stage {stage}.</p>
              </div>

              <button
                type="button"
                className="button button-outline"
                onClick={() => void refreshProfile()}
              >
                Refresh status
              </button>
            </div>

            <ol className="stage-list">
              {STAGES.map((item) => {
                const stageClass =
                  item.number < stage
                    ? "complete"
                    : item.number === stage
                      ? "active"
                      : "locked";

                return (
                  <li className={stageClass} key={item.number}>
                    <span className="stage-number">
                      {item.number < stage ? "✓" : item.number}
                    </span>
                    <strong>{item.title}</strong>
                    <small>{item.detail}</small>
                  </li>
                );
              })}
            </ol>
          </section>
        </div>

        <div className="student-dashboard-wide-card">
          <section className="portal-card finale-status-card">
            <div>
              <span className="eyebrow">STAGE 4 - GRAND FINALE</span>
              <h2>
                {user?.qualified_for_finale
                  ? "You are qualified!"
                  : "Your qualification status"}
              </h2>
              <p>
                {user?.qualified_for_finale
                  ? "Congratulations! The event details will be shared when confirmed."
                  : "Qualification happens automatically after an admin qualifies your Stage 2 video and approves at least one Stage 3 product."}
              </p>
            </div>

            <span
              className={`portal-status ${
                user?.qualified_for_finale ? "complete" : ""
              }`}
            >
              {user?.qualified_for_finale
                ? "Qualified"
                : "Not qualified yet"}
            </span>
          </section>
        </div>

        <DashboardCard title="Prize Centre">
          {loading ? (
            <p>Loading prizes...</p>
          ) : prizes.length ? (
            <div className="portal-prize-list">
              {prizes.map((prize) => {
                const unlocked = stage > prize.unlocked_at_stage;

                return (
                  <div className="portal-prize" key={prize.id}>
                    <div>
                      <strong>{prize.title}</strong>
                      <small>
                        {unlocked
                          ? prize.claimed
                            ? "Claimed"
                            : "Unlocked"
                          : `Unlock after Stage ${prize.unlocked_at_stage}`}
                      </small>
                    </div>

                    {unlocked && !prize.claimed && (
                      <button
                        type="button"
                        className="button button-outline"
                        onClick={() => void handlePrizeClaim(prize)}
                        disabled={claimingPrize === prize.id}
                      >
                        {claimingPrize === prize.id ? "Claiming..." : "Claim"}
                      </button>
                    )}
                  </div>
                );
              })}
            </div>
          ) : (
            <p>New prizes will appear here as they are announced.</p>
          )}
        </DashboardCard>

        <DashboardCard title="Notifications">
          {loading ? (
            <p>Loading notifications...</p>
          ) : notifications.length ? (
            <ul className="portal-notifications">
              {notifications.slice(0, 5).map((notification) => (
                <li
                  className={notification.is_read ? "read" : "unread"}
                  key={notification.id}
                >
                  <div>
                    <strong>{notification.title}</strong>
                    <p>{notification.message}</p>
                  </div>

                  {!notification.is_read && (
                    <button
                      type="button"
                      className="text-button"
                      onClick={() =>
                        void handleNotificationRead(notification)
                      }
                      disabled={readingNotification === notification.id}
                    >
                      Mark read
                    </button>
                  )}
                </li>
              ))}
            </ul>
          ) : (
            <p>Good news and stage updates will show up here.</p>
          )}

          {notifications.length > 5 && (
            <p className="portal-muted">
              Showing the latest five of {notifications.length} alerts.
            </p>
          )}
        </DashboardCard>
      </DashboardSection>

      <DashboardSection
        eyebrow="YOUR STUDENT ACCOUNT"
        title="My Account"
        description="Manage your registered details and competition participation."
      >
        <article className="dashboard-card">
          <div className="feature-icon">👤</div>
          <h3>My Account</h3>
          <p>
            {user?.first_name} {user?.last_name}
          </p>
          <p>{user?.email}</p>
          <p>Role: {user?.role}</p>
        </article>

        <article className="dashboard-card">
          <div className="feature-icon">🎓</div>
          <h3>Student Profile</h3>

          {studentDetails ? (
            <>
              <p>
                <strong>Registration Number:</strong>
              </p>
              <p>{studentDetails.registration_number}</p>
              <p>
                <strong>School:</strong> {studentDetails.school_name}
              </p>
              <p>
                <strong>Class:</strong> {studentDetails.class_level}
              </p>
              <p>
                <strong>Category:</strong>{" "}
                {competitionCategories.find(
                  (category) =>
                    String(category.value) ===
                    String(studentDetails.competition_category)
                )?.label || studentDetails.competition_category}
              </p>

              <span className="coming-soon">
                {studentDetails.is_approved
                  ? "Profile Approved"
                  : "Pending Profile Approval"}
              </span>
            </>
          ) : (
            <>
              <p>Your student profile has not been completed.</p>
              <button
                type="button"
                className="text-button"
                onClick={() => onNavigate("student-profile")}
              >
                Complete Student Profile →
              </button>
            </>
          )}
        </article>

        <article className="dashboard-card">
          <div className="feature-icon">🏆</div>
          <h3>Competitions</h3>
          <p>Discover available educational competitions.</p>

          <button
            type="button"
            className="text-button"
            onClick={() => onNavigate("competitions")}
          >
            Explore Competitions →
          </button>
        </article>

        <article className="dashboard-card">
          <div className="feature-icon">📋</div>
          <h3>My Competition Registrations</h3>

          <p>
            {registrations.length} competition registration(s) recorded.
          </p>

          {registrations.length > 0 ? (
            registrations.map((registration) => (
              <p key={registration.id}>
                <strong>{registration.competition_name}</strong>
                {" - "}
                {registration.status_display || registration.status}
                {registration.category_name
                  ? ` (${registration.category_name})`
                  : ""}
              </p>
            ))
          ) : (
            <p>You have not registered for a competition yet.</p>
          )}

          <button
            type="button"
            className="text-button"
            onClick={() => onNavigate("competitions")}
          >
            Find Competitions →
          </button>
        </article>
      </DashboardSection>
    </section>
  );
}
