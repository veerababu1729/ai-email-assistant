import { useMutation, useQuery } from '@tanstack/react-query';
import { useAppStore } from '../store/useAppStore';
import { apiService } from '../services/api';
import { LoginRequest, User } from '../types';

export const useAuth = () => {
  const { setUser, setLoading, addNotification } = useAppStore();

  // Check authentication status
  const checkAuth = async () => {
    if (!apiService.isAuthenticated()) {
      throw new Error('Not authenticated');
    }
    
    try {
      const user = await apiService.getCurrentUser();
      setUser(user);
      return user;
    } catch (error) {
      apiService.clearToken();
      throw error;
    }
  };

  // Login mutation
  const loginMutation = useMutation({
    mutationFn: (credentials: LoginRequest) => apiService.login(credentials),
    onSuccess: (data) => {
      setUser(data.user);
      addNotification({
        type: 'success',
        title: 'Login Successful',
        message: `Welcome back, ${data.user.email}`,
      });
    },
    onError: (error: any) => {
      addNotification({
        type: 'error',
        title: 'Login Failed',
        message: error.response?.data?.detail || 'Invalid credentials',
      });
    },
  });

  // Register mutation
  const registerMutation = useMutation({
    mutationFn: ({ email, password }: { email: string; password: string }) =>
      apiService.register(email, password),
    onSuccess: (user) => {
      addNotification({
        type: 'success',
        title: 'Registration Successful',
        message: 'Account created successfully. Please log in.',
      });
    },
    onError: (error: any) => {
      addNotification({
        type: 'error',
        title: 'Registration Failed',
        message: error.response?.data?.detail || 'Failed to create account',
      });
    },
  });

  // Logout mutation
  const logoutMutation = useMutation({
    mutationFn: apiService.logout,
    onSuccess: () => {
      setUser(null);
      addNotification({
        type: 'info',
        title: 'Logged Out',
        message: 'You have been logged out successfully',
      });
    },
    onError: (error: any) => {
      // Even if logout fails on server, clear local state
      setUser(null);
      addNotification({
        type: 'warning',
        title: 'Logout Warning',
        message: 'Logged out locally, but server logout may have failed',
      });
    },
  });

  // Gmail connection
  const gmailAuthMutation = useMutation({
    mutationFn: apiService.getGmailAuthUrl,
    onSuccess: (data) => {
      // Open Gmail auth URL in new window
      window.open(data.auth_url, 'gmail-auth', 'width=500,height=600');
    },
    onError: (error: any) => {
      addNotification({
        type: 'error',
        title: 'Gmail Auth Failed',
        message: error.response?.data?.detail || 'Failed to initiate Gmail authentication',
      });
    },
  });

  const gmailConnectMutation = useMutation({
    mutationFn: ({ code, state }: { code: string; state: string }) =>
      apiService.connectGmail(code, state),
    onSuccess: (data) => {
      addNotification({
        type: 'success',
        title: 'Gmail Connected',
        message: data.message,
      });
    },
    onError: (error: any) => {
      addNotification({
        type: 'error',
        title: 'Gmail Connection Failed',
        message: error.response?.data?.detail || 'Failed to connect Gmail',
      });
    },
  });

  // Gmail status query
  const gmailStatusQuery = useQuery({
    queryKey: ['gmail-status'],
    queryFn: apiService.getGmailStatus,
    enabled: apiService.isAuthenticated(),
    refetchInterval: 30000, // 30 seconds
  });

  return {
    // State
    user: useAppStore((state) => state.user),
    isAuthenticated: apiService.isAuthenticated(),
    gmailConnected: gmailStatusQuery.data?.connected || false,
    
    // Actions
    login: loginMutation.mutate,
    register: registerMutation.mutate,
    logout: logoutMutation.mutate,
    checkAuth,
    connectGmail: gmailAuthMutation.mutate,
    completeGmailAuth: gmailConnectMutation.mutate,
    
    // Loading states
    isLoggingIn: loginMutation.isPending,
    isRegistering: registerMutation.isPending,
    isLoggingOut: logoutMutation.isPending,
    isConnectingGmail: gmailAuthMutation.isPending || gmailConnectMutation.isPending,
    
    // Errors
    loginError: loginMutation.error,
    registerError: registerMutation.error,
    logoutError: logoutMutation.error,
    gmailError: gmailAuthMutation.error || gmailConnectMutation.error,
  };
};
