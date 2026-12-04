
import { useEffect, useState } from "react";
import {
  getProductCategories,
  getMyProducts,
  createStudentProduct,
  submitMyProduct,
  getPublishedProducts,
  getAdminProducts,
  reviewStudentProduct,
  publishStudentProduct,
  archiveStudentProduct,
} from "./api/client";
import "./YoungCreatorsStudio.css";

function getList(data) {
  return Array.isArray(data) ? data : data?.results || [];
}

function mediaUrl(value) {
  if (!value) return "";
  if (/^https?:\/\//i.test(value)) return value;

  return `http://127.0.0.1:8000${
    value.startsWith("/") ? "" : "/"
  }${value}`;
}

function ProductImage({ product }) {
  const image = mediaUrl(product.product_file || product.image_url);

  if (!image) {
    return (
      <div className="creator-image-placeholder">
        🎨
        <span>Young Creator Product</span>
      </div>
    );
  }

  return (
    <img
      className="creator-product-image"
      src={image}
      alt={product.title}
      loading="lazy"
      onError={(event) => {
        event.currentTarget.style.display = "none";
      }}
    />
  );
}

function statusLabel(status) {
  return String(status || "UNKNOWN")
    .replaceAll("_", " ")
    .toLowerCase()
    .replace(/\b\w/g, (letter) => letter.toUpperCase());
}

export default function YoungCreatorsStudio({ user, onBack }) {
  const isAdmin =
    user?.role === "ADMIN" ||
    user?.role === "STAFF" ||
    user?.is_staff ||
    user?.is_superuser;

  const isStudent = user?.role === "STUDENT";

  const [activeTab, setActiveTab] = useState(
    isAdmin ? "review" : isStudent ? "studio" : "marketplace"
  );

  const [categories, setCategories] = useState([]);
  const [myProducts, setMyProducts] = useState([]);
  const [adminProducts, setAdminProducts] = useState([]);
  const [marketplaceProducts, setMarketplaceProducts] = useState([]);

  const [selectedCategory, setSelectedCategory] = useState("");
  const [selectedFile, setSelectedFile] = useState(null);

  const [form, setForm] = useState({
    category: "",
    title: "",
    description: "",
    price: "0.00",
    currency: "NGN",
    image_url: "",
    purchase_url: "",
    parfuntish_support_url: "",
    gift_url: "",
  });

  const [reviewFeedback, setReviewFeedback] = useState({});
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");

  async function loadCategories() {
    const data = await getProductCategories();
    setCategories(getList(data));
  }

  async function loadStudentProducts() {
    if (!isStudent) return;

    const data = await getMyProducts();
    setMyProducts(getList(data));
  }

  async function loadAdminProducts() {
    if (!isAdmin) return;

    const data = await getAdminProducts();
    setAdminProducts(getList(data));
  }

  async function loadMarketplace(categoryId = selectedCategory) {
    const data = await getPublishedProducts(categoryId);
    setMarketplaceProducts(getList(data));
  }

  async function loadStudio() {
    setLoading(true);
    setError("");

    try {
      await loadCategories();

      if (isStudent) {
        await loadStudentProducts();
      }

      if (isAdmin) {
        await loadAdminProducts();
      }

      await loadMarketplace("");
      setSelectedCategory("");
    } catch (err) {
      setError(err.message || "Unable to load Young Creators Studio.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadStudio();
  }, []);

  function updateForm(field, value) {
    setForm((previous) => ({
      ...previous,
      [field]: value,
    }));
  }

  function clearMessages() {
    setError("");
    setMessage("");
  }

  async function handleCreateProduct(event) {
    event.preventDefault();
    clearMessages();

    if (!isStudent) {
      setError("Only student accounts can submit products.");
      return;
    }

    if (!form.category) {
      setError("Please select a product category.");
      return;
    }

    if (!selectedFile && !form.image_url.trim()) {
      setError(
        "Upload a product image or provide an image URL before submitting."
      );
      return;
    }

    setSaving(true);

    try {
      const productData = new FormData();

      productData.append("category", form.category);
      productData.append("title", form.title.trim());
      productData.append("description", form.description.trim());
      productData.append("price", form.price || "0.00");
      productData.append("currency", form.currency.toUpperCase());

      productData.append("image_url", form.image_url.trim());
      productData.append("purchase_url", form.purchase_url.trim());
      productData.append(
        "parfuntish_support_url",
        form.parfuntish_support_url.trim()
      );
      productData.append("gift_url", form.gift_url.trim());

      if (selectedFile) {
        productData.append("product_file", selectedFile);
      }

      await createStudentProduct(productData);

      setForm({
        category: "",
        title: "",
        description: "",
        price: "0.00",
        currency: "NGN",
        image_url: "",
        purchase_url: "",
        parfuntish_support_url: "",
        gift_url: "",
      });

      setSelectedFile(null);

      const fileInput = document.getElementById("creator-product-file");
      if (fileInput) fileInput.value = "";

      await loadStudentProducts();

      setMessage(
        "Your creative product has been saved as a draft. Submit it for administrator review when ready."
      );

      setActiveTab("studio");
    } catch (err) {
      setError(err.message || "Unable to create your product.");
    } finally {
      setSaving(false);
    }
  }

  async function handleSubmitProduct(productId) {
    clearMessages();
    setSaving(true);

    try {
      await submitMyProduct(productId);
      await loadStudentProducts();

      setMessage(
        "Your product has been submitted successfully for administrator review."
      );
    } catch (err) {
      setError(err.message || "Unable to submit your product.");
    } finally {
      setSaving(false);
    }
  }

  async function handleProductReview(productId, decision) {
    clearMessages();
    setSaving(true);

    try {
      await reviewStudentProduct(
        productId,
        decision,
        reviewFeedback[productId] || ""
      );

      await loadAdminProducts();

      setMessage(
        decision === "APPROVED"
          ? "Product approved successfully."
          : "Product rejected. Your feedback has been recorded."
      );
    } catch (err) {
      setError(err.message || "Unable to review product.");
    } finally {
      setSaving(false);
    }
  }

  async function handlePublish(productId) {
    clearMessages();
    setSaving(true);

    try {
      await publishStudentProduct(productId);
      await loadAdminProducts();
      await loadMarketplace("");

      setMessage("Product successfully published to the marketplace.");
    } catch (err) {
      setError(err.message || "Unable to publish product.");
    } finally {
      setSaving(false);
    }
  }

  async function handleArchive(productId) {
    clearMessages();

    const confirmed = window.confirm(
      "Are you sure you want to archive this published product?"
    );

    if (!confirmed) return;

    setSaving(true);

    try {
      await archiveStudentProduct(productId);
      await loadAdminProducts();
      await loadMarketplace("");

      setMessage("Product successfully archived.");
    } catch (err) {
      setError(err.message || "Unable to archive product.");
    } finally {
      setSaving(false);
    }
  }

  async function handleCategoryFilter(value) {
    setSelectedCategory(value);
    setError("");

    try {
      await loadMarketplace(value);
    } catch (err) {
      setError(err.message || "Unable to filter marketplace products.");
    }
  }

  const pendingProducts = adminProducts.filter(
    (product) =>
      product.status === "SUBMITTED" ||
      product.status === "UNDER_REVIEW"
  );

  const approvedProducts = adminProducts.filter(
    (product) => product.status === "APPROVED"
  );

  if (loading) {
    return (
      <section className="young-creators">
        <div className="creator-loading">
          Loading Young Creators Studio...
        </div>
      </section>
    );
  }

  return (
    <section className="young-creators">
      <div className="creator-header">
        <div>
          <span className="creator-eyebrow">
            BEARILLY CREATIVE COMMUNITY
          </span>

          <h1>Young Creators Studio</h1>

          <p>
            Imagine, create, showcase and share your ideas with
            the BEARILLY community.
          </p>
        </div>

        <span className="creator-header-mark">✦</span>
      </div>

      {message && (
        <div className="creator-message success">
          {message}
        </div>
      )}

      {error && (
        <div className="creator-message error">
          {error}
        </div>
      )}

      <div className="creator-tabs">
        {isStudent && (
          <>
            <button
              className={activeTab === "studio" ? "active" : ""}
              onClick={() => {
                clearMessages();
                setActiveTab("studio");
              }}
            >
              My Studio
            </button>

            <button
              className={activeTab === "create" ? "active" : ""}
              onClick={() => {
                clearMessages();
                setActiveTab("create");
              }}
            >
              Create Product
            </button>
          </>
        )}

        {isAdmin && (
          <button
            className={activeTab === "review" ? "active" : ""}
            onClick={() => {
              clearMessages();
              setActiveTab("review");
            }}
          >
            Product Review
          </button>
        )}

        <button
          className={activeTab === "marketplace" ? "active" : ""}
          onClick={() => {
            clearMessages();
            setActiveTab("marketplace");
            loadMarketplace("").catch((err) => setError(err.message));
          }}
        >
          Creator Marketplace
        </button>
      </div>

      {/* STUDENT STUDIO */}

      {activeTab === "studio" && isStudent && (
        <div className="creator-workspace">
          <div className="creator-section-heading">
            <div>
              <h2>My Creations</h2>
              <p>Manage your products and track their review status.</p>
            </div>

            <button
              className="creator-button primary"
              onClick={() => {
                clearMessages();
                setActiveTab("create");
              }}
            >
              + Create Product
            </button>
          </div>

          <div className="creator-stat-grid">
            <article>
              <span>Total Products</span>
              <strong>{myProducts.length}</strong>
            </article>

            <article>
              <span>Pending Review</span>
              <strong>
                {
                  myProducts.filter(
                    (item) =>
                      item.status === "SUBMITTED" ||
                      item.status === "UNDER_REVIEW"
                  ).length
                }
              </strong>
            </article>

            <article>
              <span>Approved</span>
              <strong>
                {
                  myProducts.filter(
                    (item) =>
                      item.status === "APPROVED" ||
                      item.status === "PUBLISHED"
                  ).length
                }
              </strong>
            </article>
          </div>

          {myProducts.length === 0 ? (
            <div className="creator-empty">
              <span>🎨</span>
              <h3>Your creative journey starts here</h3>
              <p>
                You have not added any products yet.
                Create your first product and share your creativity.
              </p>
              <button
                className="creator-button primary"
                onClick={() => setActiveTab("create")}
              >
                Create Your First Product
              </button>
            </div>
          ) : (
            <div className="creator-product-grid">
              {myProducts.map((product) => (
                <article className="creator-product-card" key={product.id}>
                  <ProductImage product={product} />

                  <div className="creator-product-content">
                    <span
                      className={`creator-status ${String(
                        product.status
                      ).toLowerCase()}`}
                    >
                      {statusLabel(product.status)}
                    </span>

                    <h3>{product.title}</h3>

                    <p className="creator-category">
                      {product.category_name || "Creative Product"}
                    </p>

                    <p className="creator-description">
                      {product.description}
                    </p>

                    <strong className="creator-price">
                      {product.currency}{" "}
                      {Number(product.price || 0).toFixed(2)}
                    </strong>

                    {product.reviewer_feedback && (
                      <div className="creator-feedback">
                        <strong>Administrator feedback</strong>
                        <p>{product.reviewer_feedback}</p>
                      </div>
                    )}

                    {product.status === "DRAFT" && (
                      <button
                        className="creator-button primary full"
                        disabled={saving}
                        onClick={() => handleSubmitProduct(product.id)}
                      >
                        Submit for Review
                      </button>
                    )}

                    {product.status === "SUBMITTED" ||
                    product.status === "UNDER_REVIEW" ? (
                      <p className="creator-review-note">
                        Your product is awaiting administrator review.
                      </p>
                    ) : null}

                    {product.status === "PUBLISHED" && (
                      <span className="creator-published-label">
                        Available in Marketplace
                      </span>
                    )}
                  </div>
                </article>
              ))}
            </div>
          )}
        </div>
      )}

      {/* CREATE PRODUCT */}

      {activeTab === "create" && isStudent && (
        <div className="creator-workspace">
          <div className="creator-section-heading">
            <div>
              <h2>Create a New Product</h2>
              <p>
                Tell the BEARILLY community about something you have created.
              </p>
            </div>
          </div>

          {categories.length === 0 ? (
            <div className="creator-empty">
              <h3>No product categories available</h3>
              <p>
                Please contact BEARILLY administration to configure
                active product categories.
              </p>
            </div>
          ) : (
            <form
              className="creator-form"
              onSubmit={handleCreateProduct}
            >
              <label>
                Product Category
                <select
                  required
                  value={form.category}
                  onChange={(event) =>
                    updateForm("category", event.target.value)
                  }
                >
                  <option value="">Choose a product category</option>

                  {categories.map((category) => (
                    <option key={category.id} value={category.id}>
                      {category.name}
                    </option>
                  ))}
                </select>
              </label>

              <label>
                Product Title
                <input
                  required
                  maxLength="255"
                  value={form.title}
                  onChange={(event) =>
                    updateForm("title", event.target.value)
                  }
                  placeholder="Give your creation a name"
                />
              </label>

              <label>
                Product Description
                <textarea
                  required
                  rows="5"
                  value={form.description}
                  onChange={(event) =>
                    updateForm("description", event.target.value)
                  }
                  placeholder="Describe what you have created, how it works and what makes it special..."
                />
              </label>

              <div className="creator-form-grid">
                <label>
                  Price
                  <input
                    type="number"
                    min="0"
                    step="0.01"
                    required
                    value={form.price}
                    onChange={(event) =>
                      updateForm("price", event.target.value)
                    }
                  />
                </label>

                <label>
                  Currency
                  <select
                    value={form.currency}
                    onChange={(event) =>
                      updateForm("currency", event.target.value)
                    }
                  >
                    <option value="NGN">NGN — Nigerian Naira</option>
                    <option value="USD">USD — US Dollar</option>
                    <option value="AED">AED — UAE Dirham</option>
                    <option value="GBP">GBP — British Pound</option>
                  </select>
                </label>
              </div>

              <label>
                Product Image
                <input
                  id="creator-product-file"
                  type="file"
                  accept="image/*"
                  onChange={(event) =>
                    setSelectedFile(event.target.files?.[0] || null)
                  }
                />
                <small>
                  Choose an image that clearly shows your creation.
                </small>
              </label>

              <label>
                Or Product Image URL
                <input
                  type="url"
                  value={form.image_url}
                  onChange={(event) =>
                    updateForm("image_url", event.target.value)
                  }
                  placeholder="https://example.com/product-image.jpg"
                />
              </label>

              <label>
                Product Purchase URL (Optional)
                <input
                  type="url"
                  value={form.purchase_url}
                  onChange={(event) =>
                    updateForm("purchase_url", event.target.value)
                  }
                  placeholder="Product purchase link"
                />
              </label>

              <label>
                Parfuntish Support URL (Optional)
                <input
                  type="url"
                  value={form.parfuntish_support_url}
                  onChange={(event) =>
                    updateForm(
                      "parfuntish_support_url",
                      event.target.value
                    )
                  }
                  placeholder="Parfuntish support or product link"
                />
              </label>

              <label>
                Gift URL (Optional)
                <input
                  type="url"
                  value={form.gift_url}
                  onChange={(event) =>
                    updateForm("gift_url", event.target.value)
                  }
                  placeholder="Gift or promotional link"
                />
              </label>

              <div className="creator-guidance">
                <strong>Submission process</strong>
                <p>
                  Your product is first saved as a draft.
                  You can then submit it for administrator review.
                  Only approved and published products appear in
                  the public marketplace.
                </p>
              </div>

              <div className="creator-form-actions">
                <button
                  type="button"
                  className="creator-button outline"
                  onClick={() => setActiveTab("studio")}
                >
                  Cancel
                </button>

                <button
                  type="submit"
                  className="creator-button primary"
                  disabled={saving}
                >
                  {saving ? "Saving Product..." : "Save Product Draft"}
                </button>
              </div>
            </form>
          )}
        </div>
      )}

      {/* ADMIN PRODUCT MODERATION */}

      {activeTab === "review" && isAdmin && (
        <div className="creator-workspace">
          <div className="creator-section-heading">
            <div>
              <h2>Product Moderation</h2>
              <p>
                Review student products before approving and publishing them.
              </p>
            </div>

            <button
              className="creator-button outline"
              onClick={() => loadAdminProducts()}
              disabled={saving}
            >
              Refresh Reviews
            </button>
          </div>

          <div className="creator-stat-grid">
            <article>
              <span>Awaiting Review</span>
              <strong>{pendingProducts.length}</strong>
            </article>

            <article>
              <span>Approved</span>
              <strong>{approvedProducts.length}</strong>
            </article>

            <article>
              <span>All Products</span>
              <strong>{adminProducts.length}</strong>
            </article>
          </div>

          {adminProducts.length === 0 ? (
            <div className="creator-empty">
              <span>✓</span>
              <h3>No product submissions</h3>
              <p>
                Student product submissions will appear here for moderation.
              </p>
            </div>
          ) : (
            <div className="creator-product-grid">
              {adminProducts.map((product) => (
                <article className="creator-product-card" key={product.id}>
                  <ProductImage product={product} />

                  <div className="creator-product-content">
                    <span
                      className={`creator-status ${String(
                        product.status
                      ).toLowerCase()}`}
                    >
                      {statusLabel(product.status)}
                    </span>

                    <h3>{product.title}</h3>

                    <p>
                      <strong>Student:</strong>{" "}
                      {product.student_name || "Student"}
                    </p>

                    <p className="creator-category">
                      {product.category_name || "Product Category"}
                    </p>

                    <p className="creator-description">
                      {product.description}
                    </p>

                    <strong className="creator-price">
                      {product.currency}{" "}
                      {Number(product.price || 0).toFixed(2)}
                    </strong>

                    {product.reviewer_feedback && (
                      <div className="creator-feedback">
                        <strong>Previous feedback</strong>
                        <p>{product.reviewer_feedback}</p>
                      </div>
                    )}

                    {(product.status === "SUBMITTED" ||
                      product.status === "UNDER_REVIEW") && (
                      <>
                        <label className="creator-feedback-input">
                          Review Feedback
                          <textarea
                            rows="3"
                            value={reviewFeedback[product.id] || ""}
                            onChange={(event) =>
                              setReviewFeedback((previous) => ({
                                ...previous,
                                [product.id]: event.target.value,
                              }))
                            }
                            placeholder="Enter feedback for the student..."
                          />
                        </label>

                        <div className="creator-review-actions">
                          <button
                            className="creator-button primary"
                            disabled={saving}
                            onClick={() =>
                              handleProductReview(product.id, "APPROVED")
                            }
                          >
                            Approve
                          </button>

                          <button
                            className="creator-button danger"
                            disabled={saving}
                            onClick={() =>
                              handleProductReview(product.id, "REJECTED")
                            }
                          >
                            Reject
                          </button>
                        </div>
                      </>
                    )}

                    {product.status === "APPROVED" && (
                      <button
                        className="creator-button primary full"
                        disabled={saving}
                        onClick={() => handlePublish(product.id)}
                      >
                        Publish to Marketplace
                      </button>
                    )}

                    {product.status === "PUBLISHED" && (
                      <button
                        className="creator-button danger full"
                        disabled={saving}
                        onClick={() => handleArchive(product.id)}
                      >
                        Archive Product
                      </button>
                    )}
                  </div>
                </article>
              ))}
            </div>
          )}
        </div>
      )}

      {/* PUBLIC MARKETPLACE */}

      {activeTab === "marketplace" && (
        <div className="creator-workspace">
          <div className="creator-section-heading">
            <div>
              <h2>Creator Marketplace</h2>
              <p>
                Discover approved and published products created by
                BEARILLY students.
              </p>
            </div>
          </div>

          <div className="creator-filter">
            <label>
              Filter by Category
              <select
                value={selectedCategory}
                onChange={(event) =>
                  handleCategoryFilter(event.target.value)
                }
              >
                <option value="">All Categories</option>

                {categories.map((category) => (
                  <option key={category.id} value={category.id}>
                    {category.name}
                  </option>
                ))}
              </select>
            </label>

            <button
              className="creator-button outline"
              onClick={() => loadMarketplace()}
            >
              Refresh Marketplace
            </button>
          </div>

          {marketplaceProducts.length === 0 ? (
            <div className="creator-empty">
              <span>🛍️</span>
              <h3>No published products yet</h3>
              <p>
                Approved student creations will appear here when
                administrators publish them.
              </p>
            </div>
          ) : (
            <div className="creator-product-grid">
              {marketplaceProducts.map((product) => (
                <article className="creator-product-card" key={product.id}>
                  <ProductImage product={product} />

                  <div className="creator-product-content">
                    <span className="creator-status published">
                      Published
                    </span>

                    <h3>{product.title}</h3>

                    <p className="creator-category">
                      {product.category_name || "Student Creation"}
                    </p>

                    <p className="creator-description">
                      {product.description}
                    </p>

                    <p>
                      <strong>Creator:</strong>{" "}
                      {product.student_name || "BEARILLY Student"}
                    </p>

                    <strong className="creator-price">
                      {product.currency}{" "}
                      {Number(product.price || 0).toFixed(2)}
                    </strong>

                    {product.parfuntish_support_url && (
                      <a
                        className="creator-external-link"
                        href={product.parfuntish_support_url}
                        target="_blank"
                        rel="noreferrer"
                      >
                        Visit Parfuntish Support →
                      </a>
                    )}

                    {product.purchase_url && (
                      <a
                        className="creator-external-link"
                        href={product.purchase_url}
                        target="_blank"
                        rel="noreferrer"
                      >
                        View Purchase Link →
                      </a>
                    )}

                    {product.gift_url && (
                      <a
                        className="creator-external-link"
                        href={product.gift_url}
                        target="_blank"
                        rel="noreferrer"
                      >
                        View Gift Link →
                      </a>
                    )}
                  </div>
                </article>
              ))}
            </div>
          )}
        </div>
      )}

      <div className="creator-footer">
        <p>
          BEARILLY Young Creators Studio · Imagine. Create. Inspire.
        </p>

        {onBack && (
          <button
            className="creator-button outline"
            onClick={onBack}
          >
            Back to Dashboard
          </button>
        )}
      </div>
    </section>
  );
}
