import { useCallback, useEffect, useState } from "react";
import {
  createProductOrderRequest,
  createStudentProduct,
  getMyProducts,
  getMyProductOrderRequests,
  getProductCatalogue,
  supportProduct,
} from "./api.js";

const TEMPLATES = [
  "Poster",
  "Learning resource",
  "Science model",
  "Digital artwork",
  "Community solution",
  "Other",
];

function getList(data) {
  return Array.isArray(data) ? data : data?.results || [];
}

function ProductCard({
  product,
  onSupport,
  supporting,
  signedIn,
  canSupport,
  canRequest,
  onRequest,
  requesting,
  requestStatus,
}) {
  return (
    <article className="portal-card public-product-card">
      <div className="product-card-art" aria-hidden="true">
        ✦
      </div>
      <div className="product-card-content">
        <span className="portal-status">{product.template_type}</span>
        <h3>{product.title}</h3>
        <p>{product.description || "A young creator's new idea."}</p>
        {product.is_owner && (
          <span className="portal-muted">Your creation</span>
        )}
        {product.price_display && (
          <strong className="product-price">{product.price_display}</strong>
        )}
        <div className="product-card-footer">
          <span>
            ♥ {product.support_count} support
            {product.support_count === 1 ? "" : "s"}
          </span>
          {canSupport && (
            <button
              type="button"
              className="button button-outline"
              onClick={() => onSupport(product)}
              disabled={product.supported_by_me || supporting === product.id}
            >
              {!signedIn
                ? "Sign in to support"
                : product.supported_by_me
                  ? "Supported"
                  : supporting === product.id
                    ? "Saving…"
                    : "Support"}
            </button>
          )}
        </div>
        {canRequest && (
          <button
            type="button"
            className="button button-primary full-width"
            onClick={() => onRequest(product)}
            disabled={Boolean(requestStatus) || requesting === product.id}
          >
            {requestStatus
              ? `Request ${requestStatus}`
              : requesting === product.id
                ? "Sending request…"
                : signedIn
                  ? "Request purchase"
                  : "Sign in to request"}
          </button>
        )}
      </div>
    </article>
  );
}

export default function YoungCreatorsStudio({
  user,
  currentStage = user?.current_stage,
  onBack,
  onNavigate,
}) {
  const isStudent = user?.role === "student";
  const stageThreeOpen = isStudent && Number(currentStage) >= 3;
  const [activeTab, setActiveTab] = useState(
    stageThreeOpen ? "studio" : "gallery"
  );
  const [myProducts, setMyProducts] = useState([]);
  const [orderRequests, setOrderRequests] = useState([]);
  const [catalogue, setCatalogue] = useState([]);
  const [form, setForm] = useState({
    title: "",
    template_type: TEMPLATES[0],
    description: "",
    price_display: "",
  });
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [supporting, setSupporting] = useState(null);
  const [requesting, setRequesting] = useState(null);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");

  const loadProducts = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const [ownData, orderData, catalogueData] = await Promise.all([
        isStudent ? getMyProducts() : Promise.resolve([]),
        isStudent ? getMyProductOrderRequests() : Promise.resolve([]),
        getProductCatalogue(),
      ]);
      setMyProducts(getList(ownData));
      setOrderRequests(getList(orderData));
      setCatalogue(getList(catalogueData));
    } catch (loadError) {
      setError(loadError.message || "Unable to load the Creators Studio.");
    } finally {
      setLoading(false);
    }
  }, [isStudent]);

  useEffect(() => {
    let active = true;
    Promise.all([
      isStudent ? getMyProducts() : Promise.resolve([]),
      isStudent ? getMyProductOrderRequests() : Promise.resolve([]),
      getProductCatalogue(),
    ])
      .then(([ownData, orderData, catalogueData]) => {
        if (!active) return;
        setMyProducts(getList(ownData));
        setOrderRequests(getList(orderData));
        setCatalogue(getList(catalogueData));
      })
      .catch((loadError) => {
        if (active) {
          setError(loadError.message || "Unable to load the Creators Studio.");
        }
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, [isStudent]);

  async function handleSubmitProduct(event) {
    event.preventDefault();
    setError("");
    setMessage("");
    setSaving(true);
    try {
      await createStudentProduct({
        ...form,
        title: form.title.trim(),
        description: form.description.trim(),
        price_display: form.price_display.trim(),
      });
      setForm({
        title: "",
        template_type: TEMPLATES[0],
        description: "",
        price_display: "",
      });
      setMessage("Your idea was sent to the team for approval.");
      setActiveTab("studio");
      await loadProducts();
    } catch (saveError) {
      setError(saveError.message || "Unable to submit your product.");
    } finally {
      setSaving(false);
    }
  }

  async function handleSupport(product) {
    if (!user) {
      onNavigate?.("login");
      return;
    }
    if (product.supported_by_me) return;
    setError("");
    setMessage("");
    setSupporting(product.id);
    try {
      const updated = await supportProduct(product.id);
      setCatalogue((current) =>
        current.map((item) =>
          item.id === updated.id
            ? { ...updated, supported_by_me: true }
            : item
        )
      );
      setMessage(`You supported “${product.title}”. Thank you!`);
    } catch (supportError) {
      setError(supportError.message || "Unable to support this product.");
    } finally {
      setSupporting(null);
    }
  }

  async function handleRequestPurchase(product) {
    if (!isStudent) {
      onNavigate?.("login");
      return;
    }
    if (orderRequests.some((request) => request.product === product.id)) return;

    setError("");
    setMessage("");
    setRequesting(product.id);
    try {
      const created = await createProductOrderRequest(product.id);
      setOrderRequests((current) => [created, ...current]);
      setMessage(
        `Your request for “${product.title}” was sent. The team will follow up; no payment was taken.`
      );
    } catch (requestError) {
      setError(requestError.message || "Unable to send the purchase request.");
    } finally {
      setRequesting(null);
    }
  }

  return (
    <section className="portal-page">
      <div className="portal-page-heading">
        <div>
          <span className="eyebrow">STAGE 3</span>
          <h1>Young Creators Studio</h1>
          <p>
            Build a helpful idea, share it with the community, and cheer on
            other young creators.
          </p>
        </div>
        {onBack && (
          <button
            type="button"
            className="button button-outline"
            onClick={onBack}
          >
            Back
          </button>
        )}
      </div>

      {error && <div className="alert alert-error">{error}</div>}
      {message && <div className="alert alert-success">{message}</div>}

      <div className="portal-tabs">
        {stageThreeOpen && (
          <button
            type="button"
            className={activeTab === "studio" ? "active" : ""}
            onClick={() => setActiveTab("studio")}
          >
            My Studio
          </button>
        )}
        <button
          type="button"
          className={activeTab === "gallery" ? "active" : ""}
          onClick={() => setActiveTab("gallery")}
        >
          Community catalogue
        </button>
      </div>

      {isStudent && orderRequests.length > 0 && (
        <section className="portal-card purchase-requests">
          <h2>My purchase requests</h2>
          <ul className="portal-plain-list">
            {orderRequests.map((request) => (
              <li key={request.id}>
                <strong>{request.product_title}</strong>
                <span className="portal-status">{request.status}</span>
              </li>
            ))}
          </ul>
          <p className="portal-muted">
            These are requests for follow-up, not completed sales. No online
            payment is taken.
          </p>
        </section>
      )}

      {loading ? (
        <div className="portal-card portal-loading">Loading products…</div>
      ) : activeTab === "studio" && stageThreeOpen ? (
        <div className="portal-admin-columns">
          <section className="portal-card">
            <h2>Share a new creation</h2>
            <p>
              Pick a template and tell us how your idea could help. The team
              checks each product before it appears in the community catalogue.
            </p>
            <form className="portal-form" onSubmit={handleSubmitProduct}>
              <label>
                Product title
                <input
                  required
                  maxLength="255"
                  value={form.title}
                  onChange={(event) =>
                    setForm({ ...form, title: event.target.value })
                  }
                  placeholder="Give your idea a name"
                />
              </label>
              <label>
                Template
                <select
                  value={form.template_type}
                  onChange={(event) =>
                    setForm({ ...form, template_type: event.target.value })
                  }
                >
                  {TEMPLATES.map((template) => (
                    <option key={template}>{template}</option>
                  ))}
                </select>
              </label>
              <label>
                Tell us about it
                <textarea
                  rows="5"
                  value={form.description}
                  onChange={(event) =>
                    setForm({ ...form, description: event.target.value })
                  }
                  placeholder="What does it do? Who could it help?"
                />
              </label>
              <label>
                Price or availability (optional)
                <input
                  maxLength="100"
                  value={form.price_display}
                  onChange={(event) =>
                    setForm({ ...form, price_display: event.target.value })
                  }
                  placeholder="For example: Free"
                />
              </label>
              <button
                type="submit"
                className="button button-primary"
                disabled={saving}
              >
                {saving ? "Sending…" : "Submit for approval"}
              </button>
            </form>
          </section>

          <section className="portal-card">
            <h2>My products ({myProducts.length})</h2>
            {myProducts.length ? (
              <ul className="portal-plain-list">
                {myProducts.map((product) => (
                  <li key={product.id}>
                    <div>
                      <strong>{product.title}</strong>
                      <span>
                        {product.template_type} · {product.approval_status}
                      </span>
                    </div>
                    <span className="portal-status">
                      {product.support_count} support
                      {product.support_count === 1 ? "" : "s"}
                    </span>
                  </li>
                ))}
              </ul>
            ) : (
              <p>Your submitted creations will appear here.</p>
            )}
          </section>
        </div>
      ) : (
        <section>
          {!stageThreeOpen && user && (
            <div className="portal-card portal-lock-note">
              <strong>Stage 3 is not unlocked yet.</strong>
              <p>
                You can browse approved creations now. Submit your own product
                after the team qualifies your Stage 2 pitch.
              </p>
            </div>
          )}
          {catalogue.length ? (
            <div className="portal-card-grid">
              {catalogue.map((product) => (
                <ProductCard
                  key={product.id}
                  product={product}
                  onSupport={handleSupport}
                  supporting={supporting}
                  signedIn={Boolean(user)}
                  canSupport={
                    (!user || isStudent) && !product.is_owner
                  }
                  canRequest={
                    (!user || isStudent) && !product.is_owner
                  }
                  onRequest={handleRequestPurchase}
                  requesting={requesting}
                  requestStatus={
                    orderRequests.find(
                      (request) => request.product === product.id
                    )?.status
                  }
                />
              ))}
            </div>
          ) : (
            <div className="portal-card portal-empty">
              <h2>No approved creations yet</h2>
              <p>Check back soon to see what the young creators build.</p>
            </div>
          )}
        </section>
      )}
    </section>
  );
}
