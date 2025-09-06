import axios, { AxiosInstance, AxiosResponse } from 'axios';
import { 
  LoginRequest, 
  LoginResponse, 
  User, 
  Email, 
  EmailListResponse, 
  EmailFilter,
  Response,
  DashboardStats,
  AnalyticsData,
  ApiError
} from '../types';

class ApiService {
  private api: AxiosInstance;
  private token: string | null = null;

  constructor() {
    this.api = axios.create({
      baseURL: process.env.REACT_APP_API_URL || 'http://localhost:8000/api',
      timeout: 10000,
      headers: {
        'Content-Type': 'application/json',
      },
    });

    // Request interceptor to add auth token
    this.api.interceptors.request.use(
      (config) => {
        if (this.token) {
          config.headers.Authorization = `Bearer ${this.token}`;
        }
        return config;
      },
      (error) => {
        return Promise.reject(error);
      }
    );

    // Response interceptor for error handling
    this.api.interceptors.response.use(
      (response) => response,
      (error) => {
        if (error.response?.status === 401) {
          this.clearToken();
          window.location.href = '/login';
        }
        return Promise.reject(error);
      }
    );

    // Load token from localStorage
    this.loadToken();
  }

  private loadToken(): void {
    const token = localStorage.getItem('auth_token');
    if (token) {
      this.setToken(token);
    }
  }

  setToken(token: string): void {
    this.token = token;
    localStorage.setItem('auth_token', token);
  }

  clearToken(): void {
    this.token = null;
    localStorage.removeItem('auth_token');
  }

  isAuthenticated(): boolean {
    return !!this.token;
  }

  // Auth endpoints
  async login(credentials: LoginRequest): Promise<LoginResponse> {
    const response: AxiosResponse<LoginResponse> = await this.api.post('/auth/login', credentials);
    this.setToken(response.data.token);
    return response.data;
  }

  async register(email: string, password: string): Promise<User> {
    const response: AxiosResponse<User> = await this.api.post('/auth/register', {
      email,
      password,
    });
    return response.data;
  }

  async getCurrentUser(): Promise<User> {
    const response: AxiosResponse<User> = await this.api.get('/auth/me');
    return response.data;
  }

  async logout(): Promise<void> {
    await this.api.post('/auth/logout');
    this.clearToken();
  }

  async getGmailAuthUrl(): Promise<{ auth_url: string; state: string }> {
    const response = await this.api.get('/auth/gmail/auth');
    return response.data;
  }

  async connectGmail(code: string, state: string): Promise<{ message: string; connected: boolean }> {
    const response = await this.api.post('/auth/gmail/callback', { code, state });
    return response.data;
  }

  async getGmailStatus(): Promise<{ connected: boolean; error?: string }> {
    const response = await this.api.get('/auth/gmail/status');
    return response.data;
  }

  // Email endpoints
  async fetchEmails(): Promise<{ message: string; total_fetched: number; new_processed: number }> {
    const response = await this.api.post('/emails/fetch');
    return response.data;
  }

  async getEmails(
    page: number = 1,
    limit: number = 20,
    filters?: EmailFilter
  ): Promise<EmailListResponse> {
    const params = new URLSearchParams({
      page: page.toString(),
      limit: limit.toString(),
    });

    if (filters) {
      Object.entries(filters).forEach(([key, value]) => {
        if (value !== undefined && value !== null && value !== '') {
          params.append(key, value.toString());
        }
      });
    }

    const response: AxiosResponse<EmailListResponse> = await this.api.get(
      `/emails/list?${params.toString()}`
    );
    return response.data;
  }

  async getEmail(emailId: number): Promise<Email> {
    const response: AxiosResponse<Email> = await this.api.get(`/emails/${emailId}`);
    return response.data;
  }

  async analyzeEmail(emailId: number): Promise<{
    message: string;
    sentiment: any;
    priority: any;
    extracted_info: any;
  }> {
    const response = await this.api.post(`/emails/${emailId}/analyze`);
    return response.data;
  }

  async generateResponse(emailId: number): Promise<Response> {
    const response: AxiosResponse<Response> = await this.api.post(`/emails/${emailId}/generate-response`);
    return response.data;
  }

  async sendResponse(emailId: number, responseId: number): Promise<{ message: string }> {
    const response = await this.api.post(`/emails/${emailId}/send-response`, {
      response_id: responseId,
    });
    return response.data;
  }

  async getDashboardStats(): Promise<DashboardStats> {
    const response: AxiosResponse<DashboardStats> = await this.api.get('/emails/dashboard/stats');
    return response.data;
  }

  // Analytics endpoints
  async getAnalytics(period: '24h' | '7d' | '30d' = '24h'): Promise<AnalyticsData[]> {
    const response: AxiosResponse<AnalyticsData[]> = await this.api.get(
      `/analytics/stats?period=${period}`
    );
    return response.data;
  }

  // Utility methods
  async healthCheck(): Promise<{ status: string; version: string }> {
    const response = await this.api.get('/health');
    return response.data;
  }

  async getApiStatus(): Promise<{
    api_version: string;
    debug_mode: boolean;
    database_connected: boolean;
    services: Record<string, string>;
  }> {
    const response = await this.api.get('/status');
    return response.data;
  }
}

// Create singleton instance
export const apiService = new ApiService();
export default apiService;
