import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { 
  Search, 
  Filter, 
  RefreshCw, 
  Mail, 
  MailOpen,
  AlertTriangle,
  Clock,
  CheckCircle,
  User
} from 'lucide-react';
import { useEmails, useFetchEmails } from '../../hooks/useEmails';
import { useAppStore } from '../../store/useAppStore';
import { Email, EmailFilter } from '../../types';
import LoadingSpinner from '../common/LoadingSpinner';

const EmailList: React.FC = () => {
  const { filters, updateFilters } = useAppStore();
  const [searchTerm, setSearchTerm] = useState(filters.search || '');
  const [showFilters, setShowFilters] = useState(false);
  const [currentPage, setCurrentPage] = useState(1);
  const [pageSize] = useState(20);

  const { data, isLoading, error } = useEmails(currentPage, pageSize, filters);
  const { mutate: fetchEmails, isPending: isFetching } = useFetchEmails();

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault();
    updateFilters({ search: searchTerm });
    setCurrentPage(1);
  };

  const handleFilterChange = (newFilters: Partial<EmailFilter>) => {
    updateFilters(newFilters);
    setCurrentPage(1);
  };

  const handleFetchEmails = () => {
    fetchEmails();
  };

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

  const getStatusIcon = (status: string) => {
    switch (status) {
      case 'new':
        return <Mail className="w-4 h-4 text-gray-400" />;
      case 'analyzed':
        return <CheckCircle className="w-4 h-4 text-primary-500" />;
      case 'response_generated':
        return <CheckCircle className="w-4 h-4 text-warning-500" />;
      case 'responded':
        return <CheckCircle className="w-4 h-4 text-success-500" />;
      case 'resolved':
        return <CheckCircle className="w-4 h-4 text-success-600" />;
      default:
        return <Mail className="w-4 h-4 text-gray-400" />;
    }
  };

  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-64">
        <LoadingSpinner size="lg" text="Loading emails..." />
      </div>
    );
  }

  if (error) {
    return (
      <div className="bg-danger-50 border border-danger-200 rounded-md p-4">
        <h3 className="text-sm font-medium text-danger-800">
          Error loading emails
        </h3>
        <p className="mt-1 text-sm text-danger-700">
          {error.message || 'Failed to load emails'}
        </p>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Emails</h1>
          <p className="mt-1 text-sm text-gray-600">
            Manage and respond to customer emails
          </p>
        </div>
        <button
          onClick={handleFetchEmails}
          disabled={isFetching}
          className="btn-primary"
        >
          <RefreshCw className={`w-4 h-4 mr-2 ${isFetching ? 'animate-spin' : ''}`} />
          {isFetching ? 'Fetching...' : 'Fetch Emails'}
        </button>
      </div>

      {/* Search and Filters */}
      <div className="card">
        <form onSubmit={handleSearch} className="flex items-center space-x-4">
          <div className="flex-1 relative">
            <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 w-4 h-4 text-gray-400" />
            <input
              type="text"
              placeholder="Search emails..."
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              className="input pl-10"
            />
          </div>
          <button type="submit" className="btn-primary">
            Search
          </button>
          <button
            type="button"
            onClick={() => setShowFilters(!showFilters)}
            className="btn-secondary"
          >
            <Filter className="w-4 h-4 mr-2" />
            Filters
          </button>
        </form>

        {/* Filter options */}
        {showFilters && (
          <div className="mt-4 pt-4 border-t border-gray-200">
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              <div>
                <label className="label">Status</label>
                <select
                  value={filters.status || ''}
                  onChange={(e) => handleFilterChange({ status: e.target.value || undefined })}
                  className="input"
                >
                  <option value="">All Status</option>
                  <option value="new">New</option>
                  <option value="analyzed">Analyzed</option>
                  <option value="response_generated">Response Generated</option>
                  <option value="responded">Responded</option>
                  <option value="resolved">Resolved</option>
                </select>
              </div>
              <div>
                <label className="label">Sentiment</label>
                <select
                  value={filters.sentiment || ''}
                  onChange={(e) => handleFilterChange({ sentiment: e.target.value || undefined })}
                  className="input"
                >
                  <option value="">All Sentiments</option>
                  <option value="positive">Positive</option>
                  <option value="negative">Negative</option>
                  <option value="neutral">Neutral</option>
                </select>
              </div>
              <div>
                <label className="label">Priority</label>
                <select
                  value={filters.priority || ''}
                  onChange={(e) => {
                    const priority = e.target.value;
                    if (priority === 'high') {
                      handleFilterChange({ priority_min: 60, priority_max: 100 });
                    } else if (priority === 'medium') {
                      handleFilterChange({ priority_min: 40, priority_max: 59 });
                    } else if (priority === 'low') {
                      handleFilterChange({ priority_min: 0, priority_max: 39 });
                    } else {
                      handleFilterChange({ priority_min: undefined, priority_max: undefined });
                    }
                  }}
                  className="input"
                >
                  <option value="">All Priorities</option>
                  <option value="high">High (60-100)</option>
                  <option value="medium">Medium (40-59)</option>
                  <option value="low">Low (0-39)</option>
                </select>
              </div>
            </div>
          </div>
        )}
      </div>

      {/* Email List */}
      <div className="card">
        {!data || data.emails.length === 0 ? (
          <div className="text-center py-12">
            <Mail className="w-12 h-12 text-gray-400 mx-auto mb-4" />
            <h3 className="text-lg font-medium text-gray-900 mb-2">No emails found</h3>
            <p className="text-gray-500">
              {filters.search || filters.status || filters.sentiment || filters.priority
                ? 'Try adjusting your filters'
                : 'No emails have been fetched yet'
              }
            </p>
          </div>
        ) : (
          <div className="space-y-3">
            {data.emails.map((email) => (
              <div
                key={email.id}
                className="flex items-start space-x-4 p-4 border border-gray-200 rounded-lg hover:bg-gray-50 transition-colors"
              >
                <div className="flex-shrink-0">
                  <div className="w-10 h-10 bg-gray-100 rounded-full flex items-center justify-center">
                    <User className="w-5 h-5 text-gray-600" />
                  </div>
                </div>

                <div className="flex-1 min-w-0">
                  <div className="flex items-center justify-between">
                    <div className="flex items-center space-x-2">
                      <p className="text-sm font-medium text-gray-900 truncate">
                        {email.sender}
                      </p>
                      <span className="text-xs text-gray-500">
                        {email.sender_email}
                      </span>
                    </div>
                    <div className="flex items-center space-x-2">
                      <span
                        className={`inline-flex items-center px-2 py-1 rounded-full text-xs font-medium ${getPriorityColor(email.priority)}`}
                      >
                        {getPriorityLabel(email.priority)}
                      </span>
                      {getStatusIcon(email.status)}
                    </div>
                  </div>

                  <p className="text-sm font-medium text-gray-900 mt-1">
                    {email.subject}
                  </p>

                  <p className="text-sm text-gray-600 mt-1 line-clamp-2">
                    {email.body.substring(0, 150)}...
                  </p>

                  <div className="flex items-center justify-between mt-2">
                    <div className="flex items-center space-x-4 text-xs text-gray-500">
                      <span>
                        {new Date(email.timestamp).toLocaleDateString()}
                      </span>
                      {email.sentiment && (
                        <span className={`capitalize ${
                          email.sentiment === 'positive' ? 'text-success-600' :
                          email.sentiment === 'negative' ? 'text-danger-600' :
                          'text-gray-600'
                        }`}>
                          {email.sentiment}
                        </span>
                      )}
                    </div>

                    <Link
                      to={`/emails/${email.id}`}
                      className="text-sm text-primary-600 hover:text-primary-500 font-medium"
                    >
                      View details →
                    </Link>
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}

        {/* Pagination */}
        {data && data.total_pages > 1 && (
          <div className="mt-6 flex items-center justify-between">
            <div className="text-sm text-gray-700">
              Showing {((currentPage - 1) * pageSize) + 1} to {Math.min(currentPage * pageSize, data.total)} of {data.total} results
            </div>
            <div className="flex space-x-2">
              <button
                onClick={() => setCurrentPage(prev => Math.max(prev - 1, 1))}
                disabled={currentPage === 1}
                className="btn-secondary disabled:opacity-50 disabled:cursor-not-allowed"
              >
                Previous
              </button>
              <span className="px-3 py-2 text-sm text-gray-700">
                Page {currentPage} of {data.total_pages}
              </span>
              <button
                onClick={() => setCurrentPage(prev => Math.min(prev + 1, data.total_pages))}
                disabled={currentPage === data.total_pages}
                className="btn-secondary disabled:opacity-50 disabled:cursor-not-allowed"
              >
                Next
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};

export default EmailList;
