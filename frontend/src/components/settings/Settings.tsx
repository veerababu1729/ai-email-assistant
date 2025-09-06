import React, { useState } from 'react';
import { User, Mail, Bell, Shield, Save } from 'lucide-react';
import { useAuth } from '../../hooks/useAuth';

const Settings: React.FC = () => {
  const { user, gmailConnected, connectGmail } = useAuth();
  const [settings, setSettings] = useState({
    notifications: {
      email: true,
      push: false,
      sms: false,
    },
    preferences: {
      theme: 'light',
      language: 'en',
      timezone: 'UTC',
    },
    gmail: {
      autoFetch: true,
      fetchInterval: 5,
      filters: 'support OR query OR request OR help',
    },
  });

  const handleSave = () => {
    // Save settings logic would go here
    console.log('Saving settings:', settings);
  };

  const handleGmailConnect = () => {
    connectGmail();
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Settings</h1>
        <p className="mt-1 text-sm text-gray-600">
          Manage your account settings and preferences
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Settings Navigation */}
        <div className="lg:col-span-1">
          <nav className="space-y-1">
            <a
              href="#profile"
              className="flex items-center px-3 py-2 text-sm font-medium text-primary-700 bg-primary-100 rounded-md"
            >
              <User className="w-4 h-4 mr-3" />
              Profile
            </a>
            <a
              href="#gmail"
              className="flex items-center px-3 py-2 text-sm font-medium text-gray-600 hover:bg-gray-50 rounded-md"
            >
              <Mail className="w-4 h-4 mr-3" />
              Gmail Integration
            </a>
            <a
              href="#notifications"
              className="flex items-center px-3 py-2 text-sm font-medium text-gray-600 hover:bg-gray-50 rounded-md"
            >
              <Bell className="w-4 h-4 mr-3" />
              Notifications
            </a>
            <a
              href="#security"
              className="flex items-center px-3 py-2 text-sm font-medium text-gray-600 hover:bg-gray-50 rounded-md"
            >
              <Shield className="w-4 h-4 mr-3" />
              Security
            </a>
          </nav>
        </div>

        {/* Settings Content */}
        <div className="lg:col-span-2 space-y-6">
          {/* Profile Settings */}
          <div className="card">
            <h3 className="text-lg font-medium text-gray-900 mb-4">Profile Information</h3>
            <div className="space-y-4">
              <div>
                <label className="label">Email Address</label>
                <input
                  type="email"
                  value={user?.email || ''}
                  disabled
                  className="input bg-gray-50"
                />
                <p className="mt-1 text-xs text-gray-500">
                  Email address cannot be changed
                </p>
              </div>
              <div>
                <label className="label">Account Type</label>
                <input
                  type="text"
                  value={user?.is_admin ? 'Administrator' : 'User'}
                  disabled
                  className="input bg-gray-50"
                />
              </div>
              <div>
                <label className="label">Member Since</label>
                <input
                  type="text"
                  value={user?.created_at ? new Date(user.created_at).toLocaleDateString() : ''}
                  disabled
                  className="input bg-gray-50"
                />
              </div>
            </div>
          </div>

          {/* Gmail Integration */}
          <div className="card">
            <h3 className="text-lg font-medium text-gray-900 mb-4">Gmail Integration</h3>
            <div className="space-y-4">
              <div className="flex items-center justify-between">
                <div>
                  <h4 className="text-sm font-medium text-gray-900">Gmail Connection</h4>
                  <p className="text-sm text-gray-600">
                    {gmailConnected ? 'Connected' : 'Not connected'}
                  </p>
                </div>
                <button
                  onClick={handleGmailConnect}
                  className="btn-primary"
                >
                  {gmailConnected ? 'Reconnect' : 'Connect Gmail'}
                </button>
              </div>

              {gmailConnected && (
                <div className="space-y-4">
                  <div>
                    <label className="label">Auto-fetch Emails</label>
                    <div className="flex items-center">
                      <input
                        type="checkbox"
                        checked={settings.gmail.autoFetch}
                        onChange={(e) =>
                          setSettings(prev => ({
                            ...prev,
                            gmail: { ...prev.gmail, autoFetch: e.target.checked }
                          }))
                        }
                        className="h-4 w-4 text-primary-600 focus:ring-primary-500 border-gray-300 rounded"
                      />
                      <label className="ml-2 text-sm text-gray-700">
                        Automatically fetch new emails
                      </label>
                    </div>
                  </div>

                  <div>
                    <label className="label">Fetch Interval (minutes)</label>
                    <select
                      value={settings.gmail.fetchInterval}
                      onChange={(e) =>
                        setSettings(prev => ({
                          ...prev,
                          gmail: { ...prev.gmail, fetchInterval: parseInt(e.target.value) }
                        }))
                      }
                      className="input"
                    >
                      <option value={1}>1 minute</option>
                      <option value={5}>5 minutes</option>
                      <option value={10}>10 minutes</option>
                      <option value={30}>30 minutes</option>
                    </select>
                  </div>

                  <div>
                    <label className="label">Email Filters</label>
                    <input
                      type="text"
                      value={settings.gmail.filters}
                      onChange={(e) =>
                        setSettings(prev => ({
                          ...prev,
                          gmail: { ...prev.gmail, filters: e.target.value }
                        }))
                      }
                      className="input"
                      placeholder="Gmail search query"
                    />
                    <p className="mt-1 text-xs text-gray-500">
                      Gmail search query to filter emails (e.g., "support OR query OR request")
                    </p>
                  </div>
                </div>
              )}
            </div>
          </div>

          {/* Notifications */}
          <div className="card">
            <h3 className="text-lg font-medium text-gray-900 mb-4">Notification Preferences</h3>
            <div className="space-y-4">
              <div className="flex items-center justify-between">
                <div>
                  <h4 className="text-sm font-medium text-gray-900">Email Notifications</h4>
                  <p className="text-sm text-gray-600">Receive notifications via email</p>
                </div>
                <input
                  type="checkbox"
                  checked={settings.notifications.email}
                  onChange={(e) =>
                    setSettings(prev => ({
                      ...prev,
                      notifications: { ...prev.notifications, email: e.target.checked }
                    }))
                  }
                  className="h-4 w-4 text-primary-600 focus:ring-primary-500 border-gray-300 rounded"
                />
              </div>

              <div className="flex items-center justify-between">
                <div>
                  <h4 className="text-sm font-medium text-gray-900">Push Notifications</h4>
                  <p className="text-sm text-gray-600">Receive push notifications in browser</p>
                </div>
                <input
                  type="checkbox"
                  checked={settings.notifications.push}
                  onChange={(e) =>
                    setSettings(prev => ({
                      ...prev,
                      notifications: { ...prev.notifications, push: e.target.checked }
                    }))
                  }
                  className="h-4 w-4 text-primary-600 focus:ring-primary-500 border-gray-300 rounded"
                />
              </div>

              <div className="flex items-center justify-between">
                <div>
                  <h4 className="text-sm font-medium text-gray-900">SMS Notifications</h4>
                  <p className="text-sm text-gray-600">Receive urgent notifications via SMS</p>
                </div>
                <input
                  type="checkbox"
                  checked={settings.notifications.sms}
                  onChange={(e) =>
                    setSettings(prev => ({
                      ...prev,
                      notifications: { ...prev.notifications, sms: e.target.checked }
                    }))
                  }
                  className="h-4 w-4 text-primary-600 focus:ring-primary-500 border-gray-300 rounded"
                />
              </div>
            </div>
          </div>

          {/* Save Button */}
          <div className="flex justify-end">
            <button
              onClick={handleSave}
              className="btn-primary"
            >
              <Save className="w-4 h-4 mr-2" />
              Save Settings
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};

export default Settings;
