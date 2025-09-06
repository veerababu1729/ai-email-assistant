import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { apiService } from '../services/api';
import { Email, EmailListResponse, EmailFilter, Response } from '../types';
import { useAppStore } from '../store/useAppStore';

// Query keys
export const emailKeys = {
  all: ['emails'] as const,
  lists: () => [...emailKeys.all, 'list'] as const,
  list: (filters: EmailFilter, page: number, limit: number) => 
    [...emailKeys.lists(), { filters, page, limit }] as const,
  details: () => [...emailKeys.all, 'detail'] as const,
  detail: (id: number) => [...emailKeys.details(), id] as const,
  dashboard: () => [...emailKeys.all, 'dashboard'] as const,
};

// Fetch emails with filters and pagination
export const useEmails = (
  page: number = 1,
  limit: number = 20,
  filters: EmailFilter = {}
) => {
  const { setEmails, setLoading } = useAppStore();

  return useQuery({
    queryKey: emailKeys.list(filters, page, limit),
    queryFn: () => apiService.getEmails(page, limit, filters),
    onSuccess: (data: EmailListResponse) => {
      setEmails(data.emails);
    },
    onLoadingChange: (loading) => {
      setLoading(loading);
    },
    staleTime: 30000, // 30 seconds
    refetchOnWindowFocus: false,
  });
};

// Fetch single email
export const useEmail = (emailId: number) => {
  const { setSelectedEmail } = useAppStore();

  return useQuery({
    queryKey: emailKeys.detail(emailId),
    queryFn: () => apiService.getEmail(emailId),
    enabled: !!emailId,
    onSuccess: (data: Email) => {
      setSelectedEmail(data);
    },
    staleTime: 60000, // 1 minute
  });
};

// Fetch emails from Gmail
export const useFetchEmails = () => {
  const queryClient = useQueryClient();
  const { addNotification } = useAppStore();

  return useMutation({
    mutationFn: apiService.fetchEmails,
    onSuccess: (data) => {
      addNotification({
        type: 'success',
        title: 'Emails Fetched',
        message: `Fetched ${data.total_fetched} emails, processed ${data.new_processed} new emails`,
      });
      
      // Invalidate and refetch email lists
      queryClient.invalidateQueries({ queryKey: emailKeys.lists() });
      queryClient.invalidateQueries({ queryKey: emailKeys.dashboard() });
    },
    onError: (error: any) => {
      addNotification({
        type: 'error',
        title: 'Fetch Failed',
        message: error.response?.data?.detail || 'Failed to fetch emails',
      });
    },
  });
};

// Analyze email
export const useAnalyzeEmail = () => {
  const queryClient = useQueryClient();
  const { addNotification, updateEmail } = useAppStore();

  return useMutation({
    mutationFn: (emailId: number) => apiService.analyzeEmail(emailId),
    onSuccess: (data, emailId) => {
      addNotification({
        type: 'success',
        title: 'Email Analyzed',
        message: 'Email has been analyzed for sentiment and priority',
      });

      // Update email with analysis results
      updateEmail(emailId, {
        sentiment: data.sentiment.sentiment,
        sentiment_confidence: data.sentiment.confidence,
        priority: data.priority.priority_score,
        priority_reason: data.priority.reasoning,
        issue_type: data.extracted_info.issue_type,
        urgency_indicators: data.extracted_info.urgency_indicators,
        product_mentions: data.extracted_info.product_mentions,
        contact_details: data.extracted_info.contact_details,
        status: 'analyzed',
      });

      // Invalidate related queries
      queryClient.invalidateQueries({ queryKey: emailKeys.detail(emailId) });
      queryClient.invalidateQueries({ queryKey: emailKeys.dashboard() });
    },
    onError: (error: any) => {
      addNotification({
        type: 'error',
        title: 'Analysis Failed',
        message: error.response?.data?.detail || 'Failed to analyze email',
      });
    },
  });
};

// Generate response
export const useGenerateResponse = () => {
  const queryClient = useQueryClient();
  const { addNotification, updateEmail } = useAppStore();

  return useMutation({
    mutationFn: (emailId: number) => apiService.generateResponse(emailId),
    onSuccess: (data: Response, emailId) => {
      addNotification({
        type: 'success',
        title: 'Response Generated',
        message: 'AI response has been generated successfully',
      });

      // Update email status
      updateEmail(emailId, {
        response_generated: true,
        status: 'response_generated',
      });

      // Invalidate related queries
      queryClient.invalidateQueries({ queryKey: emailKeys.detail(emailId) });
    },
    onError: (error: any) => {
      addNotification({
        type: 'error',
        title: 'Generation Failed',
        message: error.response?.data?.detail || 'Failed to generate response',
      });
    },
  });
};

// Send response
export const useSendResponse = () => {
  const queryClient = useQueryClient();
  const { addNotification, updateEmail } = useAppStore();

  return useMutation({
    mutationFn: ({ emailId, responseId }: { emailId: number; responseId: number }) =>
      apiService.sendResponse(emailId, responseId),
    onSuccess: (data, { emailId }) => {
      addNotification({
        type: 'success',
        title: 'Response Sent',
        message: 'Response has been sent successfully',
      });

      // Update email status
      updateEmail(emailId, {
        status: 'responded',
      });

      // Invalidate related queries
      queryClient.invalidateQueries({ queryKey: emailKeys.detail(emailId) });
      queryClient.invalidateQueries({ queryKey: emailKeys.dashboard() });
    },
    onError: (error: any) => {
      addNotification({
        type: 'error',
        title: 'Send Failed',
        message: error.response?.data?.detail || 'Failed to send response',
      });
    },
  });
};

// Dashboard stats
export const useDashboardStats = () => {
  const { setAnalytics } = useAppStore();

  return useQuery({
    queryKey: emailKeys.dashboard(),
    queryFn: apiService.getDashboardStats,
    onSuccess: (data) => {
      setAnalytics(data);
    },
    staleTime: 60000, // 1 minute
    refetchInterval: 300000, // 5 minutes
  });
};

// Prefetch email details
export const usePrefetchEmail = () => {
  const queryClient = useQueryClient();

  return (emailId: number) => {
    queryClient.prefetchQuery({
      queryKey: emailKeys.detail(emailId),
      queryFn: () => apiService.getEmail(emailId),
      staleTime: 60000,
    });
  };
};

// Optimistic email updates
export const useOptimisticEmailUpdate = () => {
  const queryClient = useQueryClient();
  const { updateEmail } = useAppStore();

  return (emailId: number, updates: Partial<Email>) => {
    // Update local state immediately
    updateEmail(emailId, updates);

    // Update query cache
    queryClient.setQueryData(
      emailKeys.detail(emailId),
      (old: Email | undefined) => old ? { ...old, ...updates } : old
    );

    // Update list cache
    queryClient.setQueryData(
      emailKeys.lists(),
      (old: EmailListResponse | undefined) => {
        if (!old) return old;
        return {
          ...old,
          emails: old.emails.map(email =>
            email.id === emailId ? { ...email, ...updates } : email
          ),
        };
      }
    );
  };
};
