import React from 'react';
import { render, screen } from '@testing-library/react';
import { BrowserRouter } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import App from '../App';

// Mock the useAppStore hook
jest.mock('../store/useAppStore', () => ({
  useAppStore: jest.fn(() => ({
    user: null,
    loading: false,
    setUser: jest.fn(),
    setLoading: jest.fn(),
    setError: jest.fn(),
  })),
}));

// Mock the useAuth hook
jest.mock('../hooks/useAuth', () => ({
  useAuth: jest.fn(() => ({
    checkAuth: jest.fn(),
  })),
}));

const createTestQueryClient = () =>
  new QueryClient({
    defaultOptions: {
      queries: {
        retry: false,
      },
      mutations: {
        retry: false,
      },
    },
  });

const TestWrapper: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const queryClient = createTestQueryClient();
  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>{children}</BrowserRouter>
    </QueryClientProvider>
  );
};

describe('App', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  it('renders without crashing', () => {
    render(
      <TestWrapper>
        <App />
      </TestWrapper>
    );
    
    expect(screen.getByText('AI Email Assistant API')).toBeInTheDocument();
  });

  it('shows loading spinner when loading', () => {
    const { useAppStore } = require('../store/useAppStore');
    useAppStore.mockReturnValue({
      user: null,
      loading: true,
      setUser: jest.fn(),
      setLoading: jest.fn(),
      setError: jest.fn(),
    });

    render(
      <TestWrapper>
        <App />
      </TestWrapper>
    );
    
    expect(screen.getByText('Loading...')).toBeInTheDocument();
  });

  it('redirects to login when user is not authenticated', () => {
    const { useAppStore } = require('../store/useAppStore');
    useAppStore.mockReturnValue({
      user: null,
      loading: false,
      setUser: jest.fn(),
      setLoading: jest.fn(),
      setError: jest.fn(),
    });

    render(
      <TestWrapper>
        <App />
      </TestWrapper>
    );
    
    // Should redirect to login page
    expect(window.location.pathname).toBe('/login');
  });

  it('shows main layout when user is authenticated', () => {
    const { useAppStore } = require('../store/useAppStore');
    useAppStore.mockReturnValue({
      user: { id: 1, email: 'test@example.com' },
      loading: false,
      setUser: jest.fn(),
      setLoading: jest.fn(),
      setError: jest.fn(),
    });

    render(
      <TestWrapper>
        <App />
      </TestWrapper>
    );
    
    // Should show the main layout
    expect(screen.getByText('AI Email Assistant')).toBeInTheDocument();
  });
});
