import { useState, type FormEvent } from "react";
import { Compass, Download, Lock, Monitor, Moon, Sun, Trash2, User as UserIcon } from "lucide-react";
import { useNavigate } from "react-router-dom";

import { useAuth } from "../app/AuthContext";
import { useTheme, type ThemeMode } from "../app/ThemeContext";
import { PageHeader } from "../components/layout/PageHeader";
import { SectionComingSoonBlock } from "../components/shared/SectionComingSoonBlock";
import { Badge } from "../components/ui/Badge";
import { Button } from "../components/ui/Button";
import { Card, CardDescription, CardHeader, CardTitle } from "../components/ui/Card";
import { Dialog } from "../components/ui/Dialog";
import { Input } from "../components/ui/Input";
import { ErrorBanner } from "../components/ui/StateFeedback";
import {
  ApiError,
  changeAccountPassword,
  deleteUserAccount,
  exportUserArchive,
  updateUserProfile,
} from "../services/api";

const THEME_OPTIONS: { id: ThemeMode; label: string; icon: typeof Sun }[] = [
  { id: "light", label: "Light", icon: Sun },
  { id: "dark", label: "Dark", icon: Moon },
  { id: "system", label: "System", icon: Monitor },
];

export function ProfilePage() {
  const { user, setUser, logoutUser } = useAuth();
  const { theme, setTheme } = useTheme();
  const navigate = useNavigate();

  const [displayName, setDisplayName] = useState(user?.display_name ?? "");
  const [timezone, setTimezone] = useState(user?.timezone ?? "UTC");
  const [profileNotice, setProfileNotice] = useState<string | null>(null);
  const [profileError, setProfileError] = useState<string | null>(null);

  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [passwordError, setPasswordError] = useState<string | null>(null);

  const [exporting, setExporting] = useState(false);
  const [deleteOpen, setDeleteOpen] = useState(false);
  const [deletePassword, setDeletePassword] = useState("");
  const [deleteError, setDeleteError] = useState<string | null>(null);

  const handleSaveProfile = async (e: FormEvent) => {
    e.preventDefault();
    setProfileNotice(null);
    setProfileError(null);
    try {
      const updated = await updateUserProfile({
        display_name: displayName.trim(),
        timezone: timezone.trim(),
        theme_preference: theme,
      });
      setUser(updated);
      setProfileNotice("Profile settings saved.");
    } catch (err) {
      setProfileError(err instanceof ApiError ? err.detail : "Unable to update profile.");
    }
  };

  const handleThemeSelect = async (nextTheme: ThemeMode) => {
    setTheme(nextTheme);
    if (!user) return;
    try {
      const updated = await updateUserProfile({ theme_preference: nextTheme });
      setUser(updated);
    } catch {
      // Theme remains updated locally even if offline
    }
  };

  const handleChangePassword = async (e: FormEvent) => {
    e.preventDefault();
    setPasswordError(null);
    try {
      await changeAccountPassword({
        current_password: currentPassword,
        new_password: newPassword,
      });
      setUser(null);
      navigate("/login", {
        replace: true,
        state: { notice: "Password updated. All sessions were revoked — please sign in again." },
      });
    } catch (err) {
      setPasswordError(
        err instanceof ApiError ? err.detail : "Unable to update password."
      );
    }
  };

  const handleExport = async () => {
    setExporting(true);
    setProfileError(null);
    try {
      const archive = await exportUserArchive();
      const blob = new Blob([JSON.stringify(archive, null, 2)], {
        type: "application/json",
      });
      const url = URL.createObjectURL(blob);
      const anchor = document.createElement("a");
      anchor.href = url;
      anchor.download = "wellnest-export.json";
      anchor.click();
      URL.revokeObjectURL(url);
      setProfileNotice("Downloaded your WellNest JSON export.");
    } catch (err) {
      setProfileError(err instanceof ApiError ? err.detail : "Export failed.");
    } finally {
      setExporting(false);
    }
  };

  const handleDeleteAccount = async (e: FormEvent) => {
    e.preventDefault();
    setDeleteError(null);
    try {
      await deleteUserAccount({ password: deletePassword, confirm_delete: true });
      setUser(null);
      navigate("/register", { replace: true });
    } catch (err) {
      setDeleteError(
        err instanceof ApiError ? err.detail : "Unable to delete account."
      );
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Profile & Settings"
        subtitle="Account settings, timezone boundaries, theme preferences, data export, and privacy."
      />

      {/* Appearance */}
      <Card>
        <CardHeader>
          <div>
            <CardTitle>Appearance</CardTitle>
            <CardDescription>
              Choose your preferred theme. Changes apply immediately and sync to your profile.
            </CardDescription>
          </div>
          <Badge variant="success">Active</Badge>
        </CardHeader>
        <div className="flex flex-wrap gap-2" role="group" aria-label="Theme selection">
          {THEME_OPTIONS.map((option) => {
            const Icon = option.icon;
            const active = theme === option.id;
            return (
              <Button
                key={option.id}
                variant={active ? "primary" : "secondary"}
                size="sm"
                aria-pressed={active}
                onClick={() => handleThemeSelect(option.id)}
              >
                <Icon className="h-4 w-4" aria-hidden="true" />
                <span>{option.label}</span>
              </Button>
            );
          })}
        </div>
      </Card>

      {/* Account Info & Timezone */}
      <Card>
        <CardHeader>
          <div className="flex items-center gap-2">
            <UserIcon className="h-5 w-5 text-wn-accent" aria-hidden="true" />
            <div>
              <CardTitle>Account &amp; Timezone</CardTitle>
              <CardDescription>
                Signed in as {user?.email}. Historical entry dates stay preserved when changing
                timezones.
              </CardDescription>
            </div>
          </div>
        </CardHeader>

        {profileNotice && (
          <p className="mb-3 text-xs text-wn-success">{profileNotice}</p>
        )}
        {profileError && (
          <div className="mb-3">
            <ErrorBanner message={profileError} />
          </div>
        )}

        <form onSubmit={handleSaveProfile} className="grid gap-3 sm:grid-cols-2">
          <Input
            label="Display name"
            value={displayName}
            onChange={(e) => setDisplayName(e.target.value)}
            required
          />
          <Input
            label="IANA Timezone"
            value={timezone}
            onChange={(e) => setTimezone(e.target.value)}
            hint="Example: UTC, Asia/Kolkata, America/New_York"
            required
          />
          <div className="sm:col-span-2 flex justify-end">
            <Button type="submit" size="sm">
              Save profile settings
            </Button>
          </div>
        </form>
      </Card>

      {/* Security & Data Ownership */}
      <div className="grid gap-4 md:grid-cols-2">
        <Card>
          <CardHeader>
            <div className="flex items-center gap-2">
              <Lock className="h-5 w-5 text-wn-accent" aria-hidden="true" />
              <CardTitle>Change Password</CardTitle>
            </div>
          </CardHeader>
          {passwordError && (
            <div className="mb-3">
              <ErrorBanner message={passwordError} />
            </div>
          )}
          <form onSubmit={handleChangePassword} className="space-y-3">
            <Input
              label="Current password"
              type="password"
              value={currentPassword}
              onChange={(e) => setCurrentPassword(e.target.value)}
              required
            />
            <Input
              label="New password"
              type="password"
              value={newPassword}
              onChange={(e) => setNewPassword(e.target.value)}
              hint="Minimum 8 chars with letter and number."
              required
            />
            <Button type="submit" size="sm" variant="secondary">
              Update password
            </Button>
          </form>
        </Card>

        <Card>
          <CardHeader>
            <div className="flex items-center gap-2">
              <Download className="h-5 w-5 text-wn-accent" aria-hidden="true" />
              <CardTitle>Data Export &amp; Account Deletion</CardTitle>
            </div>
          </CardHeader>
          <CardDescription className="mb-4">
            Download a complete JSON archive of your profile, moods, journals, habits, exercises,
            and achievements, or permanently delete your account.
          </CardDescription>
          <div className="flex flex-wrap gap-2">
            <Button
              size="sm"
              variant="secondary"
              onClick={handleExport}
              disabled={exporting}
            >
              <Download className="h-4 w-4" aria-hidden="true" />
              <span>{exporting ? "Preparing JSON..." : "Export JSON data"}</span>
            </Button>
            <Button
              size="sm"
              variant="danger"
              onClick={() => setDeleteOpen(true)}
            >
              <Trash2 className="h-4 w-4" aria-hidden="true" />
              <span>Delete account</span>
            </Button>
          </div>
        </Card>
      </div>

      <SectionComingSoonBlock section="profile" />

      <Card>
        <CardHeader>
          <div>
            <CardTitle>WellNest Documentation &amp; Roadmap</CardTitle>
            <CardDescription>
              Review data handling policies and planned future expansion items.
            </CardDescription>
          </div>
        </CardHeader>
        <div className="flex flex-wrap gap-2">
          <Button variant="secondary" size="sm" onClick={() => navigate("/roadmap")}>
            <Compass className="h-4 w-4" aria-hidden="true" />
            <span>Future Roadmap</span>
          </Button>
          <Button variant="secondary" size="sm" onClick={() => navigate("/privacy")}>
            Privacy Policy
          </Button>
          <Button variant="secondary" size="sm" onClick={() => navigate("/about")}>
            About WellNest
          </Button>
          <Button variant="ghost" size="sm" onClick={() => logoutUser()}>
            Sign out
          </Button>
        </div>
      </Card>

      <Dialog
        open={deleteOpen}
        onClose={() => setDeleteOpen(false)}
        title="Permanently delete account?"
      >
        <form onSubmit={handleDeleteAccount} className="space-y-4">
          <p className="text-sm text-wn-muted">
            This action permanently removes your account, moods, journal entries, habits, and
            sessions. It cannot be undone.
          </p>
          {deleteError && <ErrorBanner message={deleteError} />}
          <Input
            label="Confirm your password"
            type="password"
            value={deletePassword}
            onChange={(e) => setDeletePassword(e.target.value)}
            required
          />
          <div className="flex justify-end gap-2">
            <Button variant="secondary" onClick={() => setDeleteOpen(false)}>
              Cancel
            </Button>
            <Button type="submit" variant="danger">
              Permanently delete
            </Button>
          </div>
        </form>
      </Dialog>
    </div>
  );
}
