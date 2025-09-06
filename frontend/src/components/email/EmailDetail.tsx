import React, { useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { 
  ArrowLeft, 
  User, 
  Mail, 
  Clock, 
  AlertTriangle,
  CheckCircle,
  Send,
  RefreshCw,
  Eye,
  EyeOff
} from 'lucide-react';
import { useEmail, useAnalyzeEmail, useGenerateResponse, useSendResponse } from '../../hooks/useEmails';
import { useAppStore } from '../../store/useAppStore';
import LoadingSpinner from '../common/LoadingSpinner';

const EmailDetail: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const { addNotification } = useAppStore();
  const [showResponse, setShowResponse] = useState(false);

  const emailId = parseInt(id || '0');
  const { data: email, isLoading, error } = useEmail(emailId);
  const analyzeEmail = useAnalyzeEmail();
  const generateResponse = useGenerateResponse();
  const sendResponse = useSendResponse();

  const handleAnalyze = () => {
    analyzeEmail.mutate(emailId);
  };

  const handleGenerateResponse = () => {
    generateResponse.mutate(emailId);
  };

  const handleSendResponse = (responseId: number) => {
    sendResponse.mutate({ emailId, responseId });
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

  const getSentimentColor = (sentiment?: string) => {
    switch (sentiment) {
      case 'positive':
        return 'text-success-600 bg-success-100';
      case 'negative':
        return 'text-danger-600 bg-danger-100';
      case 'neutral':
        return 'text-gray-600 bg-gray-100';
      default:
        return 'text-gray-400 bg-gray-100';
    }
  };

  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-64">
        <LoadingSpinner size="lg" text="Loading email..." />
      </div>
    );
  }

  if (error || !email) {
    return (
      <div className="bg-danger-50 border border-danger-200 rounded-md p-4">
        <h3 className="text-sm font-medium text-danger-800">
          Error loading email
        </h3>
        <p className="mt-1 text-sm text-danger-700">
          {error?.message || 'Email not found'}
        </p>
        <button
          onClick={() => navigate('/emails')}
          className="mt-4 btn-primary"
        >
          Back to Emails
        </button>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div className="flex items-center space-x-4">
          <button
            onClick={() => navigate('/emails')}
            className="p-2 text-gray-400 hover:text-gray-600 hover:bg-gray-100 rounded-md"
          >
            <ArrowLeft className="w-5 h-5" />
          </button>
          <div>
            <h1 className="text-2xl font-bold text-gray-900">Email Details</h1>
            <p className="text-sm text-gray-600">View and manage email</p>
          </div>
        </div>

        <div className="flex items-center space-x-2">
          {email.status === 'new' && (
            <button
              onClick={handleAnalyze}
              disabled={analyzeEmail.isPending}
              className="btn-primary"
            >
              <RefreshCw className={`w-4 h-4 mr-2 ${analyzeEmail.isPending ? 'animate-spin' : ''}`} />
              Analyze
            </button>
          )}
          
          {email.status === 'analyzed' && !email.response_generated && (
            <button
              onClick={handleGenerateResponse}
              disabled={generateResponse.isPending}
              className="btn-primary"
            >
              <Send className="w-4 h-4 mr-2" />
              Generate Response
            </button>
          )}
        </div>
      </div>

      {/* Email Info */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Main Content */}
        <div className="lg:col-span-2 space-y-6">
          {/* Email Header */}
          <div className="card">
            <div className="flex items-start justify-between">
              <div className="flex items-start space-x-4">
                <div className="w-12 h-12 bg-gray-100 rounded-full flex items-center justify-center">
                  <User className="w-6 h-6 text-gray-600" />
                </div>
                <div>
                  <h3 className="text-lg font-medium text-gray-900">{email.sender}</h3>
                  <p className="text-sm text-gray-600">{email.sender_email}</p>
                  <p className="text-sm text-gray-500 mt-1">
                    {new Date(email.timestamp).toLocaleString()}
                  </p>
                </div>
              </div>
              <div className="flex items-center space-x-2">
                <span
                  className={`inline-flex items-center px-2 py-1 rounded-full text-xs font-medium ${getPriorityColor(email.priority)}`}
                >
                  {getPriorityLabel(email.priority)}
                </span>
                {email.sentiment && (
                  <span
                    className={`inline-flex items-center px-2 py-1 rounded-full text-xs font-medium ${getSentimentColor(email.sentiment)}`}
                  >
                    {email.sentiment}
                  </span>
                )}
              </div>
            </div>

            <div className="mt-4">
              <h4 className="text-lg font-medium text-gray-900">{email.subject}</h4>
            </div>
          </div>

          {/* Email Body */}
          <div className="card">
            <h4 className="text-lg font-medium text-gray-900 mb-4">Message</h4>
            <div className="prose max-w-none">
              <p className="text-gray-700 whitespace-pre-wrap">{email.body}</p>
            </div>
          </div>

          {/* Generated Response */}
          {email.response_generated && (
            <div className="card">
              <div className="flex items-center justify-between mb-4">
                <h4 className="text-lg font-medium text-gray-900">Generated Response</h4>
                <button
                  onClick={() => setShowResponse(!showResponse)}
                  className="btn-secondary"
                >
                  {showResponse ? (
                    <>
                      <EyeOff className="w-4 h-4 mr-2" />
                      Hide Response
                    </>
                  ) : (
                    <>
                      <Eye className="w-4 h-4 mr-2" />
                      Show Response
                    </>
                  )}
                </button>
              </div>
              
              {showResponse && (
                <div className="bg-gray-50 rounded-lg p-4">
                  <p className="text-gray-700 whitespace-pre-wrap">
                    [Generated response would appear here]
                  </p>
                  <div className="mt-4 flex space-x-2">
                    <button className="btn-success">
                      <Send className="w-4 h-4 mr-2" />
                      Send Response
                    </button>
                    <button className="btn-secondary">
                      Edit Response
                    </button>
                  </div>
                </div>
              )}
            </div>
          )}
        </div>

        {/* Sidebar */}
        <div className="space-y-6">
          {/* Status */}
          <div className="card">
            <h4 className="text-lg font-medium text-gray-900 mb-4">Status</h4>
            <div className="space-y-3">
              <div className="flex items-center justify-between">
                <span className="text-sm text-gray-600">Status</span>
                <span className="text-sm font-medium text-gray-900 capitalize">
                  {email.status.replace('_', ' ')}
                </span>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-sm text-gray-600">Read</span>
                <span className="text-sm font-medium text-gray-900">
                  {email.is_read ? 'Yes' : 'No'}
                </span>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-sm text-gray-600">Response Generated</span>
                <span className="text-sm font-medium text-gray-900">
                  {email.response_generated ? 'Yes' : 'No'}
                </span>
              </div>
            </div>
          </div>

          {/* Analysis Results */}
          {(email.sentiment || email.priority > 0) && (
            <div className="card">
              <h4 className="text-lg font-medium text-gray-900 mb-4">Analysis</h4>
              <div className="space-y-3">
                {email.sentiment && (
                  <div>
                    <span className="text-sm text-gray-600">Sentiment</span>
                    <div className="mt-1">
                      <span
                        className={`inline-flex items-center px-2 py-1 rounded-full text-xs font-medium ${getSentimentColor(email.sentiment)}`}
                      >
                        {email.sentiment} ({Math.round((email.sentiment_confidence || 0) * 100)}%)
                      </span>
                    </div>
                  </div>
                )}
                
                <div>
                  <span className="text-sm text-gray-600">Priority</span>
                  <div className="mt-1">
                    <span
                      className={`inline-flex items-center px-2 py-1 rounded-full text-xs font-medium ${getPriorityColor(email.priority)}`}
                    >
                      {getPriorityLabel(email.priority)} ({email.priority}/100)
                    </span>
                  </div>
                </div>

                {email.issue_type && (
                  <div>
                    <span className="text-sm text-gray-600">Issue Type</span>
                    <p className="text-sm font-medium text-gray-900 capitalize">
                      {email.issue_type.replace('_', ' ')}
                    </p>
                  </div>
                )}
              </div>
            </div>
          )}

          {/* Actions */}
          <div className="card">
            <h4 className="text-lg font-medium text-gray-900 mb-4">Actions</h4>
            <div className="space-y-2">
              <button className="w-full btn-secondary">
                Mark as Read
              </button>
              <button className="w-full btn-secondary">
                Add to Queue
              </button>
              <button className="w-full btn-secondary">
                Add Label
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default EmailDetail;
