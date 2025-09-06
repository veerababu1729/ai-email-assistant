import React from 'react';
import { Link } from 'react-router-dom';
import { Clock, User, AlertTriangle, CheckCircle, Mail } from 'lucide-react';
import { Email } from '../../types';
import { formatDistanceToNow } from 'date-fns';

interface RecentEmailsProps {
  emails: Email[];
}

const RecentEmails: React.FC<RecentEmailsProps> = ({ emails }) => {
  const getPriorityColor = (priority: number) => {
    if (priority >= 80) return 'text-danger-600 bg-danger-100';
    if (priority >= 60) return 'text-warning-600 bg-warning-100';
    if (priority >= 40) return 'text-primary-600 bg-primary-100';
    return 'text-success-600 bg-success-100';
  };

  const getPriorityLabel = (priority: number) => {
    if (priority >= 80) return 'Urgent';
    if (priority >= 60) return 'High';
    if (priority >= 40) return 'Medium';
    return 'Low';
  };

  const getSentimentColor = (sentiment?: string) => {
    switch (sentiment) {
      case 'positive':
        return 'text-success-600';
      case 'negative':
        return 'text-danger-600';
      case 'neutral':
        return 'text-gray-600';
      default:
        return 'text-gray-400';
    }
  };

  const getStatusIcon = (status: string) => {
    switch (status) {
      case 'new':
        return <Clock className="w-4 h-4 text-gray-400" />;
      case 'analyzed':
        return <CheckCircle className="w-4 h-4 text-primary-500" />;
      case 'response_generated':
        return <CheckCircle className="w-4 h-4 text-warning-500" />;
      case 'responded':
        return <CheckCircle className="w-4 h-4 text-success-500" />;
      case 'resolved':
        return <CheckCircle className="w-4 h-4 text-success-600" />;
      default:
        return <Clock className="w-4 h-4 text-gray-400" />;
    }
  };

  if (emails.length === 0) {
    return (
      <div className="card">
        <h3 className="text-lg font-medium text-gray-900 mb-4">Recent Emails</h3>
        <div className="text-center py-8">
          <Mail className="w-12 h-12 text-gray-400 mx-auto mb-4" />
          <p className="text-gray-500">No recent emails</p>
        </div>
      </div>
    );
  }

  return (
    <div className="card">
      <div className="flex items-center justify-between mb-4">
        <h3 className="text-lg font-medium text-gray-900">Recent Emails</h3>
        <Link
          to="/emails"
          className="text-sm text-primary-600 hover:text-primary-500 font-medium"
        >
          View all
        </Link>
      </div>

      <div className="space-y-3">
        {emails.map((email) => (
          <div
            key={email.id}
            className="flex items-start space-x-3 p-3 rounded-lg hover:bg-gray-50 transition-colors"
          >
            <div className="flex-shrink-0">
              <div className="w-8 h-8 bg-gray-100 rounded-full flex items-center justify-center">
                <User className="w-4 h-4 text-gray-600" />
              </div>
            </div>

            <div className="flex-1 min-w-0">
              <div className="flex items-center justify-between">
                <p className="text-sm font-medium text-gray-900 truncate">
                  {email.sender}
                </p>
                <div className="flex items-center space-x-2">
                  <span
                    className={`inline-flex items-center px-2 py-1 rounded-full text-xs font-medium ${getPriorityColor(email.priority)}`}
                  >
                    {getPriorityLabel(email.priority)}
                  </span>
                  {getStatusIcon(email.status)}
                </div>
              </div>

              <p className="text-sm text-gray-600 truncate mt-1">
                {email.subject}
              </p>

              <div className="flex items-center justify-between mt-2">
                <div className="flex items-center space-x-4 text-xs text-gray-500">
                  <span>
                    {formatDistanceToNow(new Date(email.timestamp), { addSuffix: true })}
                  </span>
                  {email.sentiment && (
                    <span className={getSentimentColor(email.sentiment)}>
                      {email.sentiment}
                    </span>
                  )}
                </div>

                <Link
                  to={`/emails/${email.id}`}
                  className="text-xs text-primary-600 hover:text-primary-500 font-medium"
                >
                  View details
                </Link>
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};

export default RecentEmails;
