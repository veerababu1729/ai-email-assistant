import React from 'react';
import { Pie } from 'react-chartjs-2';
import {
  Chart as ChartJS,
  ArcElement,
  Tooltip,
  Legend,
} from 'chart.js';

ChartJS.register(ArcElement, Tooltip, Legend);

interface SentimentChartProps {
  data: Record<string, number>;
}

const SentimentChart: React.FC<SentimentChartProps> = ({ data }) => {
  const chartData = {
    labels: Object.keys(data).map(key => 
      key.charAt(0).toUpperCase() + key.slice(1)
    ),
    datasets: [
      {
        data: Object.values(data),
        backgroundColor: [
          '#10B981', // success-500 for positive
          '#EF4444', // danger-500 for negative
          '#6B7280', // gray-500 for neutral
          '#F59E0B', // warning-500 for unknown
        ],
        borderColor: [
          '#059669', // success-600
          '#DC2626', // danger-600
          '#4B5563', // gray-600
          '#D97706', // warning-600
        ],
        borderWidth: 2,
      },
    ],
  };

  const options = {
    responsive: true,
    maintainAspectRatio: false,
    plugins: {
      legend: {
        position: 'bottom' as const,
        labels: {
          padding: 20,
          usePointStyle: true,
        },
      },
      tooltip: {
        callbacks: {
          label: (context: any) => {
            const label = context.label || '';
            const value = context.parsed;
            const total = context.dataset.data.reduce((a: number, b: number) => a + b, 0);
            const percentage = ((value / total) * 100).toFixed(1);
            return `${label}: ${value} (${percentage}%)`;
          },
        },
      },
    },
  };

  const total = Object.values(data).reduce((sum, value) => sum + value, 0);

  return (
    <div className="card">
      <div className="mb-4">
        <h3 className="text-lg font-medium text-gray-900">Sentiment Distribution</h3>
        <p className="text-sm text-gray-600">
          {total} emails analyzed
        </p>
      </div>
      
      <div className="h-64">
        <Pie data={chartData} options={options} />
      </div>
    </div>
  );
};

export default SentimentChart;
