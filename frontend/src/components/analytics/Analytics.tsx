import React from 'react';
import { Bar } from 'react-chartjs-2';
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  BarElement,
  Title,
  Tooltip,
  Legend,
} from 'chart.js';

ChartJS.register(
  CategoryScale,
  LinearScale,
  BarElement,
  Title,
  Tooltip,
  Legend
);

const Analytics: React.FC = () => {
  // Mock data for now - in real app, this would come from API
  const emailVolumeData = {
    labels: ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'],
    datasets: [
      {
        label: 'Emails Received',
        data: [12, 19, 3, 5, 2, 3, 8],
        backgroundColor: 'rgba(59, 130, 246, 0.5)',
        borderColor: 'rgba(59, 130, 246, 1)',
        borderWidth: 1,
      },
      {
        label: 'Emails Resolved',
        data: [8, 15, 2, 4, 1, 2, 6],
        backgroundColor: 'rgba(16, 185, 129, 0.5)',
        borderColor: 'rgba(16, 185, 129, 1)',
        borderWidth: 1,
      },
    ],
  };

  const responseTimeData = {
    labels: ['Week 1', 'Week 2', 'Week 3', 'Week 4'],
    datasets: [
      {
        label: 'Average Response Time (hours)',
        data: [2.5, 1.8, 2.1, 1.5],
        backgroundColor: 'rgba(245, 158, 11, 0.5)',
        borderColor: 'rgba(245, 158, 11, 1)',
        borderWidth: 1,
      },
    ],
  };

  const options = {
    responsive: true,
    maintainAspectRatio: false,
    plugins: {
      legend: {
        position: 'top' as const,
      },
    },
    scales: {
      y: {
        beginAtZero: true,
      },
    },
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Analytics</h1>
        <p className="mt-1 text-sm text-gray-600">
          Detailed insights into email performance and trends
        </p>
      </div>

      {/* Email Volume Chart */}
      <div className="card">
        <h3 className="text-lg font-medium text-gray-900 mb-4">Email Volume Trends</h3>
        <div className="h-64">
          <Bar data={emailVolumeData} options={options} />
        </div>
      </div>

      {/* Response Time Chart */}
      <div className="card">
        <h3 className="text-lg font-medium text-gray-900 mb-4">Response Time Trends</h3>
        <div className="h-64">
          <Bar data={responseTimeData} options={options} />
        </div>
      </div>

      {/* Additional Analytics */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
        <div className="card">
          <h4 className="text-lg font-medium text-gray-900 mb-4">Performance Metrics</h4>
          <div className="space-y-3">
            <div className="flex justify-between">
              <span className="text-sm text-gray-600">Avg Response Time</span>
              <span className="text-sm font-medium text-gray-900">1.8 hours</span>
            </div>
            <div className="flex justify-between">
              <span className="text-sm text-gray-600">Resolution Rate</span>
              <span className="text-sm font-medium text-gray-900">94%</span>
            </div>
            <div className="flex justify-between">
              <span className="text-sm text-gray-600">Customer Satisfaction</span>
              <span className="text-sm font-medium text-gray-900">4.2/5</span>
            </div>
          </div>
        </div>

        <div className="card">
          <h4 className="text-lg font-medium text-gray-900 mb-4">AI Performance</h4>
          <div className="space-y-3">
            <div className="flex justify-between">
              <span className="text-sm text-gray-600">Sentiment Accuracy</span>
              <span className="text-sm font-medium text-gray-900">92%</span>
            </div>
            <div className="flex justify-between">
              <span className="text-sm text-gray-600">Priority Accuracy</span>
              <span className="text-sm font-medium text-gray-900">89%</span>
            </div>
            <div className="flex justify-between">
              <span className="text-sm text-gray-600">Response Quality</span>
              <span className="text-sm font-medium text-gray-900">87%</span>
            </div>
          </div>
        </div>

        <div className="card">
          <h4 className="text-lg font-medium text-gray-900 mb-4">Trends</h4>
          <div className="space-y-3">
            <div className="flex justify-between">
              <span className="text-sm text-gray-600">Weekly Growth</span>
              <span className="text-sm font-medium text-success-600">+12%</span>
            </div>
            <div className="flex justify-between">
              <span className="text-sm text-gray-600">Peak Hours</span>
              <span className="text-sm font-medium text-gray-900">2-4 PM</span>
            </div>
            <div className="flex justify-between">
              <span className="text-sm text-gray-600">Busiest Day</span>
              <span className="text-sm font-medium text-gray-900">Tuesday</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default Analytics;
