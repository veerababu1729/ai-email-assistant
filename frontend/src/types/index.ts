// API Response Types
export interface ApiResponse<T> {
  data: T;
  message?: string;
  error?: string;
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  limit: number;
  total_pages: number;
}

// User Types
export interface User {
  id: number;
  email: string;
  is_active: boolean;
  is_admin: boolean;
  created_at: string;
  last_login?: string;
}

export interface LoginRequest {
  email: string;
  password: string;
}

export interface LoginResponse {
  user: User;
  token: string;
  gmail_connected: boolean;
}

// Email Types
export interface Email {
  id: number;
  gmail_id: string;
  sender: string;
  sender_email: string;
  subject: string;
  body: string;
  timestamp: string;
  received_at: string;
  sentiment?: 'positive' | 'negative' | 'neutral';
  sentiment_confidence?: number;
  priority: number;
  priority_reason?: string;
  status: 'new' | 'analyzed' | 'response_generated' | 'responded' | 'resolved';
  is_read: boolean;
  response_generated: boolean;
  issue_type?: string;
  urgency_indicators?: string[];
  product_mentions?: string[];
  contact_details?: Record<string, any>;
}

export interface EmailListResponse {
  emails: Email[];
  total: number;
  page: number;
  limit: number;
  total_pages: number;
}

export interface EmailFilter {
  status?: string;
  sentiment?: string;
  priority_min?: number;
  priority_max?: number;
  sender?: string;
  date_from?: string;
  date_to?: string;
  search?: string;
}

// Response Types
export interface Response {
  id: number;
  email_id: number;
  generated_response: string;
  response_type: 'ai_generated' | 'manual' | 'template';
  confidence_score?: number;
  context_used?: Record<string, any>;
  is_approved: boolean;
  is_sent: boolean;
  sent_timestamp?: string;
  created_at: string;
  updated_at?: string;
}

// Analytics Types
export interface DashboardStats {
  total_emails: number;
  unread_emails: number;
  urgent_emails: number;
  pending_responses: number;
  today_received: number;
  today_resolved: number;
  avg_response_time: number;
  sentiment_distribution: Record<string, number>;
  priority_distribution: Record<string, number>;
  recent_emails: Email[];
}

export interface AnalyticsData {
  date: string;
  total_received: number;
  total_processed: number;
  total_resolved: number;
  total_pending: number;
  positive_sentiment: number;
  negative_sentiment: number;
  neutral_sentiment: number;
  high_priority: number;
  medium_priority: number;
  low_priority: number;
  avg_response_time_minutes: number;
  total_responses_sent: number;
  ai_generated_responses: number;
  manual_responses: number;
  processing_accuracy: number;
  customer_satisfaction: number;
}

// UI State Types
export interface FilterState {
  status?: string;
  sentiment?: string;
  priority?: string;
  search?: string;
  dateRange?: {
    from: string;
    to: string;
  };
}

export interface AppState {
  user: User | null;
  emails: Email[];
  selectedEmail: Email | null;
  filters: FilterState;
  analytics: DashboardStats | null;
  loading: boolean;
  error: string | null;
}

// Chart Data Types
export interface ChartData {
  labels: string[];
  datasets: {
    label: string;
    data: number[];
    backgroundColor?: string | string[];
    borderColor?: string | string[];
    borderWidth?: number;
  }[];
}

export interface TimeSeriesData {
  date: string;
  value: number;
  label?: string;
}

// Component Props Types
export interface DashboardProps {
  emails: Email[];
  analytics: DashboardStats;
  filters: FilterState;
  onFilterChange: (filters: FilterState) => void;
  onEmailSelect: (email: Email) => void;
}

export interface EmailListProps {
  emails: Email[];
  loading: boolean;
  onEmailSelect: (email: Email) => void;
  onEmailAction: (emailId: number, action: string) => void;
}

export interface EmailDetailProps {
  email: Email;
  response?: Response;
  onResponseGenerate: (emailId: number) => void;
  onResponseSend: (emailId: number, responseId: number) => void;
  onEmailUpdate: (emailId: number, updates: Partial<Email>) => void;
}

export interface AnalyticsProps {
  data: AnalyticsData[];
  period: '24h' | '7d' | '30d';
  onPeriodChange: (period: '24h' | '7d' | '30d') => void;
}

// API Error Types
export interface ApiError {
  detail: string;
  status_code: number;
}

// Form Types
export interface LoginFormData {
  email: string;
  password: string;
}

export interface ResponseFormData {
  response: string;
  is_approved: boolean;
}

// Notification Types
export interface Notification {
  id: string;
  type: 'success' | 'error' | 'warning' | 'info';
  title: string;
  message: string;
  duration?: number;
}

// Priority and Sentiment Enums
export enum PriorityLevel {
  LOW = 'low',
  MEDIUM = 'medium',
  HIGH = 'high',
  URGENT = 'urgent'
}

export enum SentimentType {
  POSITIVE = 'positive',
  NEGATIVE = 'negative',
  NEUTRAL = 'neutral'
}

export enum EmailStatus {
  NEW = 'new',
  ANALYZED = 'analyzed',
  RESPONSE_GENERATED = 'response_generated',
  RESPONDED = 'responded',
  RESOLVED = 'resolved'
}

// Utility Types
export type SortDirection = 'asc' | 'desc';

export type SortField = 'timestamp' | 'priority' | 'sender' | 'subject';

export interface SortConfig {
  field: SortField;
  direction: SortDirection;
}

// WebSocket Types
export interface WebSocketMessage {
  type: 'email_received' | 'email_updated' | 'response_generated' | 'analytics_updated';
  data: any;
  timestamp: string;
}
