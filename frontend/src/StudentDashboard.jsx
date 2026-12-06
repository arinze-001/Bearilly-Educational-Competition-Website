import { useCallback, useEffect, useMemo, useState } from "react";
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

const STAGES = [
  { number: 1, title: "Stage 1", detail: "Online exam" },
  { number: 2, title: "Stage 2", detail: "Video pitch" },
  { number: 3, title: "Stage 3", detail: "Young Creators Studio" },
  { number: 4, title: "Stage 4", detail: "Grand finale" },
];

function getList(data) {
  return Array.isArray(data) ? data : data?.results || [];
}

function DashboardCard({ title, children, className = "" }) {
  return (
    <article className={`portal-card dashboard-section ${className}`}>
      <h2>{title}</h2>
      {children}
    </article>
  );
}

export default function StudentDashboard({ user, onNavigate, onUserUpdate }) {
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

  const loadDashboard = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const [
        examData,
        attemptData,
        prizeData,
        videoData,
        productData,
        orderRequestData,
        notificationData,
      ] = await Promise.all([
        getExaminations(),
        getExaminationAttempts(),
        getPrizes(),
        getVideoSubmissions(),
        getMyProducts(),
        getMyProductOrderRequests(),
        getNotifications(),
      ]);
      setExams(getList(examData));
      setAttempts(getList(attemptData));
      setPrizes(getList(prizeData));
      setVideos(
        getList(videoData).sort((left, right) => right.id - left.id)
      );
      setProducts(getList(productData));
      setProductOrderRequests(getList(orderRequestData));
      setNotifications(getList(notificationData));
    } catch (loadError) {
      setError(loadError.message || "Unable to load your dashboard.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    let active = true;
    async function loadInitialDashboard() {
      try {
        const [
          examData,
          attemptData,
          prizeData,
          videoData,
          productData,
          orderRequestData,
          notificationData,
        ] = await Promise.all([
          getExaminations(),
          getExaminationAttempts(),
          getPrizes(),
          getVideoSubmissions(),
          getMyProducts(),
          getMyProductOrderRequests(),
          getNotifications(),
        ]);
        if (!active) return;
        setExams(getList(examData));
        setAttempts(getList(attemptData));
        setPrizes(getList(prizeData));
        setVideos(
          getList(videoData).sort((left, right) => right.id - left.id)
        );
        setProducts(getList(productData));
        setProductOrderRequests(getList(orderRequestData));
        setNotifications(getList(notificationData));
      } catch (loadError) {
        if (active) {
          setError(loadError.message || "Unable to load your dashboard.");
        }
      } finally {
        if (active) setLoading(false);
      }
    }

    void loadInitialDashboard();
    return () => {
      active = false;
    };
  }, []);

  const matchingExams = useMemo(
    () =>
      exams.filter(
        (exam) => exam.academic_category === user?.academic_category
      ),
    [exams, user?.academic_category]
  );
  const attemptsByExam = useMemo(
    () => new Map(attempts.map((attempt) => [Number(attempt.exam), attempt])),
    [attempts]
  );
  const stage = Number(user?.current_stage || 1);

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
        current.map((item) => (item.id === updated.id ? updated : item))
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
    <section className="portal-page">
      <div className="portal-page-heading">
        <div>
          <span className="eyebrow">YOUR BEARILLY DASHBOARD</span>
          <h1>Welcome{user?.first_name ? `, ${user.first_name}` : ""}!</h1>
          <p>One step at a time — your next adventure is right here.</p>
        </div>
        <div className="competition-id">
          <span>Your competition ID</span>
          <strong>{user?.competition_id || "Loading…"}</strong>
        </div>
      </div>

      <ProfilePictureSettings user={user} onUpdated={onUserUpdate} />

      {error && <div className="alert alert-error">{error}</div>}
      {actionMessage && (
        <div className="alert alert-success">{actionMessage}</div>
      )}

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

      <section className="portal-card finale-status-card">
        <div>
          <span className="eyebrow">STAGE 4 · GRAND FINALE</span>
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
          {user?.qualified_for_finale ? "Qualified" : "Not qualified yet"}
        </span>
      </section>

      {loading ? (
        <div className="portal-card portal-loading">Loading your activities…</div>
      ) : (
        <div className="portal-card-grid dashboard-grid">
          <DashboardCard title="Stage 1 · Exam">
            {matchingExams.length ? (
              matchingExams.map((exam) => {
                const attempt = attemptsByExam.get(Number(exam.id));
                return (
                  <div className="dashboard-exam-entry" key={exam.id}>
                    <strong>{exam.subject}</strong>
                    <span>
                      {exam.questions.length} questions · {exam.duration_minutes} min
                    </span>
                    {attempt && (
                      <span>
                        Result: {attempt.score}% —{" "}
                        {attempt.passed ? "Passed" : "Not passed"}
                      </span>
                    )}
                    <button
                      type="button"
                      className="button button-primary"
                      onClick={() => onNavigate("exams")}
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

          <DashboardCard title="Stage 2 · Video pitch">
            {stage >= 2 ? (
              <>
                <p>
                  {videos.length
                    ? `${videos.length} submission${videos.length === 1 ? "" : "s"} · latest status: ${videos[0].review_status}`
                    : "Share your idea and receive an AI evaluation plus admin review."}
                </p>
                {videos[0]?.ai_score !== null &&
                  videos[0]?.ai_score !== undefined && (
                    <p>
                      Latest AI score: <strong>{videos[0].ai_score}/100</strong>
                    </p>
                  )}
                <button
                  type="button"
                  className="button button-primary"
                  onClick={() => onNavigate("videos")}
                >
                  {videos.length ? "View pitch feedback" : "Submit your pitch"}
                </button>
              </>
            ) : (
              <p>Pass Stage 1 to unlock your video pitch.</p>
            )}
          </DashboardCard>

          <DashboardCard title="Prize Centre">
            {prizes.length ? (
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
                          {claimingPrize === prize.id ? "Claiming…" : "Claim"}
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

          <DashboardCard title="Stage 3 · Young Creators Studio">
            <p>
              {stage >= 3
                ? `${products.length} product${products.length === 1 ? "" : "s"} submitted. Build something that helps your community.`
                : "Qualify through your Stage 2 review to unlock product templates and the community catalogue."}
            </p>
            <p>
              Your creations have{" "}
              {products.reduce(
                (total, product) => total + Number(product.support_count || 0),
                0
              )}{" "}
              community supports and {productOrderRequests.length} purchase
              request{productOrderRequests.length === 1 ? "" : "s"}. Requests
              are for follow-up only; no online payment is taken.
            </p>
            <button
              type="button"
              className="button button-primary"
              onClick={() => onNavigate("creators")}
            >
              {stage >= 3 ? "Open Creators Studio" : "Explore the catalogue"}
            </button>
          </DashboardCard>

          <DashboardCard title="Notifications" className="dashboard-notifications">
            {notifications.length ? (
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
                        onClick={() => void handleNotificationRead(notification)}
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
        </div>
      )}
    </section>
  );
}
