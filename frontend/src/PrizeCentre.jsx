
import { useEffect, useState } from "react";

import {
  getAccessToken,
  getMyExaminationResults,
  getPrizeCategories,
  getAvailablePrizes,
  getEligiblePrizes,
  getMyPrizeRedemptions,
  requestPrize,
  cancelPrizeRedemption,
} from "./api/client";

import "./PrizeCentre.css";

function getList(data) {
  return Array.isArray(data) ? data : data?.results || [];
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

function formatPercentage(value) {
  const number = Number(value);

  return Number.isFinite(number) ? `${number.toFixed(2)}%` : "0.00%";
}

function statusLabel(status) {
  return String(status || "PENDING")
    .replaceAll("_", " ")
    .toLowerCase()
    .replace(/\b\w/g, (letter) => letter.toUpperCase());
}

export default function PrizeCentre({ onBack }) {
  const [results, setResults] = useState([]);
  const [categories, setCategories] = useState([]);
  const [prizes, setPrizes] = useState([]);
  const [eligibleByResult, setEligibleByResult] = useState({});
  const [redemptions, setRedemptions] = useState([]);

  const [loading, setLoading] = useState(true);
  const [actionId, setActionId] = useState(null);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");

  async function loadPrizeCentre({
    showLoading = true,
    clearFeedback = true,
  } = {}) {
    if (showLoading) {
      setLoading(true);
    }

    if (clearFeedback) {
      setError("");
      setMessage("");
    }

    try {
      if (!getAccessToken()) {
        throw new Error("Please log in to access your Prize Centre.");
      }

      const [
        resultData,
        categoryData,
        prizeData,
        redemptionData,
      ] = await Promise.all([
        getMyExaminationResults(),
        getPrizeCategories(),
        getAvailablePrizes(),
        getMyPrizeRedemptions(),
      ]);

      const studentResults = getList(resultData);

      setResults(studentResults);
      setCategories(getList(categoryData));
      setPrizes(getList(prizeData));
      setRedemptions(getList(redemptionData));

      const eligibilityEntries = await Promise.all(
        studentResults.map(async (result) => {
          try {
            const data = await getEligiblePrizes(result.id);

            return {
              resultId: result.id,
              prizes: getList(data),
              failed: false,
            };
          } catch (err) {
            return {
              resultId: result.id,
              prizes: [],
              failed: true,
              reason: err.message,
            };
          }
        })
      );

      setEligibleByResult(
        Object.fromEntries(
          eligibilityEntries.map((entry) => [
            entry.resultId,
            entry.prizes,
          ])
        )
      );

      const failedRequests = eligibilityEntries.filter(
        (entry) => entry.failed
      );

      if (failedRequests.length > 0) {
        setError(
          "Some examination reward eligibility records could not be loaded. Please refresh the Prize Centre and try again."
        );
      }
    } catch (err) {
      setError(
        err.message || "Unable to load your Prize Centre."
      );
    } finally {
      if (showLoading) {
        setLoading(false);
      }
    }
  }

  useEffect(() => {
    loadPrizeCentre();
  }, []);

  async function handleRequestPrize(prizeId, resultId) {
    const confirmed = window.confirm(
      "Request this prize? The available stock will be reserved while your request is pending."
    );

    if (!confirmed) return;

    setActionId(`request-${prizeId}`);
    setError("");
    setMessage("");

    try {
      const response = await requestPrize(prizeId, resultId);

      await loadPrizeCentre({
        showLoading: false,
        clearFeedback: false,
      });

      setMessage(
        response?.message ||
          "Your prize redemption request was submitted."
      );
    } catch (err) {
      setError(
        err.message || "Unable to submit your prize request."
      );
    } finally {
      setActionId(null);
    }
  }

  async function handleCancelRedemption(redemptionId) {
    const confirmed = window.confirm(
      "Are you sure you want to cancel this prize request?"
    );

    if (!confirmed) return;

    setActionId(`cancel-${redemptionId}`);
    setError("");
    setMessage("");

    try {
      const response = await cancelPrizeRedemption(redemptionId);

      await loadPrizeCentre({
        showLoading: false,
        clearFeedback: false,
      });

      setMessage(
        response?.message ||
          "Your prize request has been cancelled."
      );
    } catch (err) {
      setError(
        err.message || "Unable to cancel this prize request."
      );
    } finally {
      setActionId(null);
    }
  }

  const totalEligible = Object.values(eligibleByResult)
    .reduce((total, list) => total + list.length, 0);

  const pendingCount = redemptions.filter(
    (item) => item.status === "PENDING"
  ).length;

  if (loading) {
    return (
      <section className="prize-page">
        <div className="prize-loading">
          Loading your BEARILLY Prize Centre...
        </div>
      </section>
    );
  }

  return (
    <section className="prize-page">
      <div className="prize-heading">
        <button
          type="button"
          className="prize-back-button"
          onClick={onBack}
        >
          ← Back to Dashboard
        </button>

        <span className="prize-eyebrow">
          BEARILLY STUDENT REWARDS
        </span>

        <h1>Prize Centre</h1>

        <p>
          Celebrate your academic achievements and explore
          rewards earned through your competition performance.
        </p>

        <button
          type="button"
          className="prize-refresh-button"
          onClick={() => loadPrizeCentre()}
          disabled={loading || actionId !== null}
        >
          Refresh Prize Centre
        </button>
      </div>

      {error && (
        <div className="prize-alert prize-alert-error">
          {error}
        </div>
      )}

      {message && (
        <div className="prize-alert prize-alert-success">
          {message}
        </div>
      )}

      <div className="prize-stat-grid">
        <article className="prize-stat-card">
          <span>Examination Results</span>
          <strong>{results.length}</strong>
        </article>

        <article className="prize-stat-card">
          <span>Eligible Rewards</span>
          <strong>{totalEligible}</strong>
        </article>

        <article className="prize-stat-card">
          <span>Pending Requests</span>
          <strong>{pendingCount}</strong>
        </article>

        <article className="prize-stat-card">
          <span>Prize Categories</span>
          <strong>{categories.length}</strong>
        </article>
      </div>

      <section className="prize-section">
        <div className="prize-section-heading">
          <div>
            <span className="prize-eyebrow">
              YOUR PERFORMANCE
            </span>
            <h2>Examination Results</h2>
          </div>
        </div>

        {results.length === 0 ? (
          <div className="prize-empty">
            <h3>No examination results yet</h3>
            <p>
              Your results and eligible rewards will appear here
              after your examination has been graded.
            </p>
          </div>
        ) : (
          <div className="prize-result-grid">
            {results.map((result) => (
              <article
                className="prize-result-card"
                key={result.id}
              >
                <span className="prize-result-label">
                  {result.competition_name}
                </span>

                <h3>{result.examination_title}</h3>

                <p>{result.category_name}</p>

                <div className="prize-score">
                  {formatPercentage(result.percentage)}
                </div>

                <div className="prize-result-details">
                  <span>
                    Score: {result.marks_obtained}/
                    {result.total_marks}
                  </span>

                  <span>
                    Correct answers: {result.correct_answers}/
                    {result.total_questions}
                  </span>
                </div>

                <span
                  className={`prize-status status-${String(
                    result.qualification_status || "pending"
                  ).toLowerCase()}`}
                >
                  {statusLabel(result.qualification_status)}
                </span>

                <small>
                  Graded: {formatDate(result.graded_at)}
                </small>
              </article>
            ))}
          </div>
        )}
      </section>

      <section className="prize-section">
        <div className="prize-section-heading">
          <div>
            <span className="prize-eyebrow">
              REWARDS YOU HAVE EARNED
            </span>
            <h2>Your Eligible Prizes</h2>
          </div>
        </div>

        {results.length === 0 ? (
          <div className="prize-empty">
            Complete an examination to discover your rewards.
          </div>
        ) : totalEligible === 0 ? (
          <div className="prize-empty">
            <h3>No eligible prizes yet</h3>
            <p>
              Keep learning and improving your results.
              Eligible rewards will appear here when your
              examination qualification and score meet the
              prize requirements.
            </p>
          </div>
        ) : (
          results.map((result) => {
            const eligiblePrizes =
              eligibleByResult[result.id] || [];

            if (!eligiblePrizes.length) return null;

            return (
              <div
                className="prize-result-group"
                key={result.id}
              >
                <h3>
                  {result.competition_name} —{" "}
                  {formatPercentage(result.percentage)}
                </h3>

                <div className="prize-item-grid">
                  {eligiblePrizes.map((prize) => (
                    <article
                      className="prize-item-card"
                      key={`${result.id}-${prize.id}`}
                    >
                      {prize.image_url ? (
                        <img
                          className="prize-item-image"
                          src={prize.image_url}
                          alt={prize.name}
                        />
                      ) : (
                        <div className="prize-image-placeholder">
                          BEARILLY REWARD
                        </div>
                      )}

                      <div className="prize-item-content">
                        <span className="prize-category">
                          {prize.category_name}
                        </span>

                        <h3>{prize.name}</h3>

                        <p>{prize.description}</p>

                        <div className="prize-item-details">
                          <span>
                            Minimum score:{" "}
                            {formatPercentage(
                              prize.minimum_percentage
                            )}
                          </span>

                          <span>
                            Stock remaining:{" "}
                            {prize.quantity_available}
                          </span>
                        </div>

                        <button
                          type="button"
                          className="prize-action-button"
                          disabled={
                            actionId !== null ||
                            Number(prize.quantity_available) <= 0
                          }
                          onClick={() =>
                            handleRequestPrize(
                              prize.id,
                              result.id
                            )
                          }
                        >
                          {actionId === `request-${prize.id}`
                            ? "Submitting..."
                            : "Request This Prize"}
                        </button>
                      </div>
                    </article>
                  ))}
                </div>
              </div>
            );
          })
        )}
      </section>

      <section className="prize-section">
        <div className="prize-section-heading">
          <div>
            <span className="prize-eyebrow">
              TRACK YOUR REWARDS
            </span>
            <h2>Redemption History</h2>
          </div>
        </div>

        {redemptions.length === 0 ? (
          <div className="prize-empty">
            You have not submitted any prize requests yet.
          </div>
        ) : (
          <div className="prize-table-wrapper">
            <table className="prize-table">
              <thead>
                <tr>
                  <th>Reference</th>
                  <th>Prize</th>
                  <th>Score</th>
                  <th>Status</th>
                  <th>Requested</th>
                  <th>Action</th>
                </tr>
              </thead>

              <tbody>
                {redemptions.map((redemption) => (
                  <tr key={redemption.id}>
                    <td>{redemption.reference}</td>

                    <td>{redemption.prize_name}</td>

                    <td>
                      {formatPercentage(
                        redemption.examination_percentage
                      )}
                    </td>

                    <td>
                      <span
                        className={`prize-status status-${String(
                          redemption.status
                        ).toLowerCase()}`}
                      >
                        {statusLabel(redemption.status)}
                      </span>
                    </td>

                    <td>
                      {formatDate(redemption.requested_at)}
                    </td>

                    <td>
                      {redemption.status === "PENDING" ? (
                        <button
                          type="button"
                          className="prize-cancel-button"
                          disabled={actionId !== null}
                          onClick={() =>
                            handleCancelRedemption(
                              redemption.id
                            )
                          }
                        >
                          {actionId ===
                          `cancel-${redemption.id}`
                            ? "Cancelling..."
                            : "Cancel"}
                        </button>
                      ) : (
                        "—"
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      <section className="prize-section">
        <div className="prize-section-heading">
          <div>
            <span className="prize-eyebrow">
              EXPLORE REWARDS
            </span>
            <h2>Prize Catalogue</h2>
            <p>
              Browse currently published prizes and their
              qualification requirements.
            </p>
          </div>
        </div>

        {prizes.length === 0 ? (
          <div className="prize-empty">
            No prizes are currently available.
          </div>
        ) : (
          <div className="prize-item-grid">
            {prizes.map((prize) => (
              <article
                className="prize-item-card"
                key={prize.id}
              >
                {prize.image_url ? (
                  <img
                    className="prize-item-image"
                    src={prize.image_url}
                    alt={prize.name}
                  />
                ) : (
                  <div className="prize-image-placeholder">
                    BEARILLY REWARD
                  </div>
                )}

                <div className="prize-item-content">
                  <span className="prize-category">
                    {prize.category_name}
                  </span>

                  <h3>{prize.name}</h3>

                  <p>{prize.description}</p>

                  <div className="prize-item-details">
                    <span>
                      Minimum score:{" "}
                      {formatPercentage(prize.minimum_percentage)}
                    </span>

                    <span>
                      Available: {prize.quantity_available}
                    </span>
                  </div>

                  <span className="prize-catalogue-note">
                    Eligibility is determined by your examination
                    results.
                  </span>
                </div>
              </article>
            ))}
          </div>
        )}
      </section>
    </section>
  );
}
