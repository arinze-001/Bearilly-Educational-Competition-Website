
import { useEffect, useState } from "react";
import {
  getAccountProfile,
  updateAccountProfile,
} from "./api/client";
import "./ProfilePictureSettings.css";

export default function ProfilePictureSettings({ user, onUpdated }) {
  const [profile, setProfile] = useState(user || {});
  const [selectedFile, setSelectedFile] = useState(null);
  const [selectedPreview, setSelectedPreview] = useState("");
  const [saving, setSaving] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  useEffect(() => {
    let active = true;

    async function loadProfile() {
      try {
        const data = await getAccountProfile();

        if (active) {
          setProfile(data);
          onUpdated?.(data);
        }
      } catch (err) {
        if (active) {
          setError(err.message || "Unable to load profile information.");
        }
      } finally {
        if (active) setLoading(false);
      }
    }

    loadProfile();

    return () => {
      active = false;
    };
  }, [user?.id]);

  useEffect(() => {
    if (!selectedFile) {
      setSelectedPreview("");
      return undefined;
    }

    const objectUrl = URL.createObjectURL(selectedFile);
    setSelectedPreview(objectUrl);

    return () => URL.revokeObjectURL(objectUrl);
  }, [selectedFile]);

  const previewUrl =
    selectedPreview || profile?.profile_picture_url || null;

  function handleFileChange(event) {
    const file = event.target.files?.[0];

    setError("");
    setSuccess("");

    if (!file) {
      setSelectedFile(null);
      return;
    }

    const allowedTypes = [
      "image/jpeg",
      "image/png",
      "image/webp",
    ];

    if (!allowedTypes.includes(file.type)) {
      setError("Choose a JPEG, PNG or WEBP image.");
      event.target.value = "";
      return;
    }

    if (file.size > 5 * 1024 * 1024) {
      setError("Your profile picture must not exceed 5 MB.");
      event.target.value = "";
      return;
    }

    setSelectedFile(file);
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

      setProfile(updatedProfile);
      setSelectedFile(null);
      onUpdated?.(updatedProfile);
      setSuccess("Your profile picture was updated successfully.");
    } catch (err) {
      setError(err.message || "Unable to upload your profile picture.");
    } finally {
      setSaving(false);
    }
  }

  const accountName =
    `${profile?.first_name || ""} ${profile?.last_name || ""}`.trim() ||
    profile?.username ||
    "Account";

  if (loading) {
    return (
      <section className="profile-picture-panel">
        <p>Loading profile picture...</p>
      </section>
    );
  }

  return (
    <section className="profile-picture-panel">
      <div className="profile-picture-heading">
        <div>
          <span className="profile-picture-eyebrow">
            ACCOUNT SETTINGS
          </span>
          <h2>Profile Picture</h2>
          <p>Personalise your BEARILLY account.</p>
        </div>
      </div>

      <div className="profile-picture-content">
        <div className="profile-picture-preview">
          {previewUrl ? (
            <img src={previewUrl} alt={`${accountName} profile`} />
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
