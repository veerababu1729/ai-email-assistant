import React from 'react';
import { useDashboardStats } from '../../hooks/useEmails';
import StatsCards from './StatsCards';
import RecentEmails from './RecentEmails';
import SentimentChart from './SentimentChart';
import PriorityChart from './PriorityChart';
import LoadingSpinner from '../common/LoadingSpinner';

const Dashboard: React.FC = () => {
  const { data: stats, isLoading, error } = useDashboardStats();

  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-64">
        <LoadingSpinner size="lg" text="Loading dashboard..." />
      </div>
    );
  }

  if (error) {
    return (
      <div className="bg-danger-50 border border-danger-200 rounded-md p-4">
        <h3 className="text-sm font-medium text-danger-800">
          Error loading dashboard
        </h3>
        <p className="mt-1 text-sm text-danger-700">
          {error.message || 'Failed to load dashboard data'}
        </p>
      </div>
    );
  }

  if (!stats) {
    return (
      <div className="text-center py-12">
        <p className="text-gray-500">No dashboard data available</p>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Page header */}
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Dashboard</h1>
        <p className="mt-1 text-sm text-gray-600">
          Overview of your email management system
        </p>
      </div>

      {/* Stats cards */}
      <StatsCards stats={stats} />

      {/* Charts row */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <SentimentChart data={stats.sentiment_distribution} />
        <PriorityChart data={stats.priority_distribution} />
      </div>

      {/* Recent emails */}
      <RecentEmails emails={stats.recent_emails} />
    </div>
  );
};

export default Dashboard;
