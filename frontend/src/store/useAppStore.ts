import { create } from 'zustand';
import { devtools, persist } from 'zustand/middleware';
import { 
  AppState, 
  User, 
  Email, 
  FilterState, 
  DashboardStats, 
  Notification 
} from '../types';

interface AppStore extends AppState {
  // Actions
  setUser: (user: User | null) => void;
  setEmails: (emails: Email[]) => void;
  addEmail: (email: Email) => void;
  updateEmail: (emailId: number, updates: Partial<Email>) => void;
  setSelectedEmail: (email: Email | null) => void;
  setFilters: (filters: FilterState) => void;
  updateFilters: (updates: Partial<FilterState>) => void;
  setAnalytics: (analytics: DashboardStats | null) => void;
  setLoading: (loading: boolean) => void;
  setError: (error: string | null) => void;
  clearError: () => void;
  
  // Notifications
  notifications: Notification[];
  addNotification: (notification: Omit<Notification, 'id'>) => void;
  removeNotification: (id: string) => void;
  clearNotifications: () => void;
  
  // UI State
  sidebarOpen: boolean;
  setSidebarOpen: (open: boolean) => void;
  toggleSidebar: () => void;
  
  // Theme
  theme: 'light' | 'dark';
  setTheme: (theme: 'light' | 'dark') => void;
  toggleTheme: () => void;
}

export const useAppStore = create<AppStore>()(
  devtools(
    persist(
      (set, get) => ({
        // Initial state
        user: null,
        emails: [],
        selectedEmail: null,
        filters: {},
        analytics: null,
        loading: false,
        error: null,
        notifications: [],
        sidebarOpen: true,
        theme: 'light',

        // User actions
        setUser: (user) => set({ user }),

        // Email actions
        setEmails: (emails) => set({ emails }),
        
        addEmail: (email) => set((state) => ({
          emails: [email, ...state.emails]
        })),
        
        updateEmail: (emailId, updates) => set((state) => ({
          emails: state.emails.map(email =>
            email.id === emailId ? { ...email, ...updates } : email
          ),
          selectedEmail: state.selectedEmail?.id === emailId 
            ? { ...state.selectedEmail, ...updates }
            : state.selectedEmail
        })),
        
        setSelectedEmail: (email) => set({ selectedEmail: email }),

        // Filter actions
        setFilters: (filters) => set({ filters }),
        
        updateFilters: (updates) => set((state) => ({
          filters: { ...state.filters, ...updates }
        })),

        // Analytics actions
        setAnalytics: (analytics) => set({ analytics }),

        // Loading and error actions
        setLoading: (loading) => set({ loading }),
        setError: (error) => set({ error }),
        clearError: () => set({ error: null }),

        // Notification actions
        addNotification: (notification) => {
          const id = Math.random().toString(36).substr(2, 9);
          const newNotification = { ...notification, id };
          
          set((state) => ({
            notifications: [...state.notifications, newNotification]
          }));

          // Auto-remove notification after duration
          if (notification.duration !== 0) {
            setTimeout(() => {
              get().removeNotification(id);
            }, notification.duration || 5000);
          }
        },
        
        removeNotification: (id) => set((state) => ({
          notifications: state.notifications.filter(n => n.id !== id)
        })),
        
        clearNotifications: () => set({ notifications: [] }),

        // UI actions
        setSidebarOpen: (open) => set({ sidebarOpen: open }),
        toggleSidebar: () => set((state) => ({ sidebarOpen: !state.sidebarOpen })),

        // Theme actions
        setTheme: (theme) => set({ theme }),
        toggleTheme: () => set((state) => ({ 
          theme: state.theme === 'light' ? 'dark' : 'light' 
        })),
      }),
      {
        name: 'ai-email-assistant-store',
        partialize: (state) => ({
          user: state.user,
          theme: state.theme,
          sidebarOpen: state.sidebarOpen,
        }),
      }
    ),
    {
      name: 'ai-email-assistant-store',
    }
  )
);

// Selectors for better performance
export const useUser = () => useAppStore((state) => state.user);
export const useEmails = () => useAppStore((state) => state.emails);
export const useSelectedEmail = () => useAppStore((state) => state.selectedEmail);
export const useFilters = () => useAppStore((state) => state.filters);
export const useAnalytics = () => useAppStore((state) => state.analytics);
export const useLoading = () => useAppStore((state) => state.loading);
export const useError = () => useAppStore((state) => state.error);
export const useNotifications = () => useAppStore((state) => state.notifications);
export const useSidebarOpen = () => useAppStore((state) => state.sidebarOpen);
export const useTheme = () => useAppStore((state) => state.theme);

// Action selectors
export const useAppActions = () => useAppStore((state) => ({
  setUser: state.setUser,
  setEmails: state.setEmails,
  addEmail: state.addEmail,
  updateEmail: state.updateEmail,
  setSelectedEmail: state.setSelectedEmail,
  setFilters: state.setFilters,
  updateFilters: state.updateFilters,
  setAnalytics: state.setAnalytics,
  setLoading: state.setLoading,
  setError: state.setError,
  clearError: state.clearError,
  addNotification: state.addNotification,
  removeNotification: state.removeNotification,
  clearNotifications: state.clearNotifications,
  setSidebarOpen: state.setSidebarOpen,
  toggleSidebar: state.toggleSidebar,
  setTheme: state.setTheme,
  toggleTheme: state.toggleTheme,
}));
