
import { useEffect, useState } from "react";
import {
  getProfilePictureBlob,
  updateAccountProfile,
} from "./api.js";
import "./ProfilePictureSettings.css";

export default function ProfilePictureSettings({ user, onUpdated }) {
  const [selectedFile, setSelectedFile] = useState(null);
  const [selectedPreview, setSelectedPreview] = useState("");
  const [savedPreview, setSavedPreview] = useState("");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const hasProfilePicture = Boolean(user?.profile_picture_url);

  useEffect(() => {
    let active = true;

    async function loadPicture() {
      try {
        const blob = await getProfilePictureBlob();
        const preview = URL.createObjectURL(blob);
        if (active) {
          setSavedPreview(preview);
        } else {
          URL.revokeObjectURL(preview);
        }
      } catch (err) {
        if (active) {
          setError(err.message || "Unable to load your profile picture.");
        }
      }
    }

    if (hasProfilePicture) void loadPicture();

    return () => {
      active = false;
    };
  }, [user?.id, hasProfilePicture]);

  useEffect(() => {
    if (!savedPreview) return undefined;
    return () => URL.revokeObjectURL(savedPreview);
  }, [savedPreview]);

  useEffect(() => {
    if (!selectedPreview) return undefined;
    return () => URL.revokeObjectURL(selectedPreview);
  }, [selectedPreview]);

  function handleFileChange(event) {
    const file = event.target.files?.[0];

    setError("");
    setSuccess("");

    if (!file) {
      setSelectedFile(null);
      setSelectedPreview("");
      return;
    }

    const allowedTypes = [
      "image/jpeg",
      "image/png",
      "image/webp",
    ];

    if (!allowedTypes.includes(file.type)) {
      setError("Choose a JPEG, PNG or WEBP image.");
      setSelectedFile(null);
      setSelectedPreview("");
      event.target.value = "";
      return;
    }

    if (file.size > 5 * 1024 * 1024) {
      setError("Your profile picture must not exceed 5 MB.");
      setSelectedFile(null);
      setSelectedPreview("");
      event.target.value = "";
      return;
    }

    setSelectedFile(file);
    setSelectedPreview(URL.createObjectURL(file));
  }

  async function handleUpload() {
    if (!selectedFile) {
      setError("Please select a profile picture first.");
      return;
    }

    setSaving(true);
    setError("");
    setSuccess("");

    try {
      const formData = new FormData();
      formData.append("profile_picture", selectedFile);

      const updatedProfile = await updateAccountProfile(formData);
      setSelectedFile(null);
      setSelectedPreview("");
      onUpdated?.(updatedProfile);
      setSuccess("Your profile picture was updated successfully.");
      if (updatedProfile.profile_picture_url) {
        try {
          const blob = await getProfilePictureBlob();
          setSavedPreview(URL.createObjectURL(blob));
        } catch (previewError) {
          setError(
            previewError.message ||
              "Picture saved, but its preview could not be loaded."
          );
        }
      }
    } catch (err) {
      setError(err.message || "Unable to upload your profile picture.");
    } finally {
      setSaving(false);
    }
  }

  const accountName =
    `${user?.first_name || ""} ${user?.last_name || ""}`.trim() ||
    user?.username ||
    "Account";
  const accountLabel =
    user?.role === "admin"
      ? "ADMIN ACCOUNT SETTINGS"
      : "STUDENT ACCOUNT SETTINGS";

  return (
    <section className="profile-picture-panel">
      <div className="profile-picture-heading">
        <div>
          <span className="profile-picture-eyebrow">{accountLabel}</span>
          <h2>Profile Picture</h2>
          <p>
            Personalise your BEARILLY account. Only you can view this picture.
          </p>
        </div>
      </div>

      <div className="profile-picture-content">
        <div className="profile-picture-preview">
          {selectedPreview || savedPreview ? (
            <img
              src={selectedPreview || savedPreview}
              alt={`${accountName} profile`}
            />
          ) : (
            <span>{accountName.charAt(0).toUpperCase()}</span>
          )}
        </div>

        <div className="profile-picture-controls">
          <strong>{accountName}</strong>
          <p>JPEG, PNG or WEBP. Maximum file size: 5 MB.</p>

          <label className="profile-picture-file-label">
            Choose Picture
            <input
              type="file"
              accept="image/jpeg,image/png,image/webp"
              onChange={handleFileChange}
            />
          </label>

          {selectedFile && (
            <p className="profile-picture-selected">
              Selected: {selectedFile.name}
            </p>
          )}

          <button
            type="button"
            className="profile-picture-save"
            onClick={handleUpload}
            disabled={!selectedFile || saving}
          >
            {saving ? "Uploading..." : "Save Profile Picture"}
          </button>
        </div>
      </div>

      {error && (
        <div className="profile-picture-message error">
          {error}
        </div>
      )}

      {success && (
        <div className="profile-picture-message success">
          {success}
        </div>
      )}
    </section>
  );
}
