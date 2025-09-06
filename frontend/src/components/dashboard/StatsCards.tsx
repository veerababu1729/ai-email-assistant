import React from 'react';
import { 
  Mail, 
  MailOpen, 
  AlertTriangle, 
  Clock,
  TrendingUp,
  CheckCircle
} from 'lucide-react';
import { DashboardStats } from '../../types';

interface StatsCardsProps {
  stats: DashboardStats;
}

const StatsCards: React.FC<StatsCardsProps> = ({ stats }) => {
  const cards = [
    {
      title: 'Total Emails',
      value: stats.total_emails.toLocaleString(),
      icon: Mail,
      color: 'text-primary-600',
      bgColor: 'bg-primary-100',
      change: null,
    },
    {
      title: 'Unread Emails',
      value: stats.unread_emails.toLocaleString(),
      icon: MailOpen,
      color: 'text-warning-600',
      bgColor: 'bg-warning-100',
      change: stats.unread_emails > 0 ? 'Needs attention' : null,
    },
    {
      title: 'Urgent Emails',
      value: stats.urgent_emails.toLocaleString(),
      icon: AlertTriangle,
      color: 'text-danger-600',
      bgColor: 'bg-danger-100',
      change: stats.urgent_emails > 0 ? 'High priority' : null,
    },
    {
      title: 'Pending Responses',
      value: stats.pending_responses.toLocaleString(),
      icon: Clock,
      color: 'text-secondary-600',
      bgColor: 'bg-secondary-100',
      change: stats.pending_responses > 0 ? 'Awaiting response' : null,
    },
    {
      title: 'Today Received',
      value: stats.today_received.toLocaleString(),
      icon: TrendingUp,
      color: 'text-success-600',
      bgColor: 'bg-success-100',
      change: stats.today_received > 0 ? 'New today' : null,
    },
    {
      title: 'Today Resolved',
      value: stats.today_resolved.toLocaleString(),
      icon: CheckCircle,
      color: 'text-success-600',
      bgColor: 'bg-success-100',
      change: stats.today_resolved > 0 ? 'Completed today' : null,
    },
  ];

  return (
    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6 gap-4">
      {cards.map((card, index) => {
        const Icon = card.icon;
        return (
          <div key={index} className="card">
            <div className="flex items-center">
              <div className={`p-2 rounded-lg ${card.bgColor}`}>
                <Icon className={`w-6 h-6 ${card.color}`} />
              </div>
              <div className="ml-4">
                <p className="text-sm font-medium text-gray-600">{card.title}</p>
                <p className="text-2xl font-bold text-gray-900">{card.value}</p>
                {card.change && (
                  <p className="text-xs text-gray-500 mt-1">{card.change}</p>
                )}
              </div>
            </div>
          </div>
        );
      })}
    </div>
  );
};

export default StatsCards;
