
import { useEffect, useMemo, useState, type FormEvent } from "react";
import {
  LayoutDashboard,
  MessageSquare,
  Users,
  Building2,
  ChartNoAxesCombined,
  Bell,
  LogOut,
  Menu,
  X,
  Send,
  Sparkles,
  RefreshCw,
  Wallet,
  TrendingUp,
  TrendingDown,
  CalendarDays,
  ChevronLeft,
  ChevronRight,
  AlertCircle,
  UserCircle,
  Bot,
  Plus,
  ShieldCheck,
  Check,
} from "lucide-react";

import {
  login,
  getCurrentUser,
  getUsers,
  getUserDetail,
  getBranches,
  getBranchDetail,
  getNetSales,
  getActiveCustomers,
  getTopServices,
  getOverdueBalances,
  getMonthlyComparison,
  sendAssistantMessage,
  getConversationHistory,
  logout,
  getConversations,
  type User,
  type UserDetail,
  type Branch,
  type BranchDetail,
  type TopService,
  type OverdueCustomer,
  type ConversationMessage,
  type Conversation,
} from "./api";

type Page =
  | "dashboard"
  | "assistant"
  | "analytics"
  | "users"
  | "branches";

const navigation = [
  { id: "dashboard", label: "داشبورد", icon: LayoutDashboard },
  { id: "assistant", label: "دستیار هوشمند", icon: MessageSquare },
  { id: "analytics", label: "تحلیل فروش", icon: ChartNoAxesCombined },
  { id: "users", label: "کاربران", icon: Users },
  { id: "branches", label: "شعب", icon: Building2 },
] as const;

function todayISO(): string {
  const date = new Date();
  const localDate = new Date(
    date.getTime() - date.getTimezoneOffset() * 60000,
  );
  return localDate.toISOString().slice(0, 10);
}

function monthToApiDate(value: string): string {
  return `${value}-01`;
}

function currentMonthISO(): string {
  return todayISO().slice(0, 7);
}

function previousMonthISO(): string {
  const date = new Date();
  date.setDate(1);
  date.setMonth(date.getMonth() - 1);

  const localDate = new Date(
    date.getTime() - date.getTimezoneOffset() * 60000,
  );

  return localDate.toISOString().slice(0, 7);
}

function yearStartISO(): string {
  return `${new Date().getFullYear()}-01-01`;
}

function formatNumber(value: number | null | undefined): string {
  return new Intl.NumberFormat("fa-IR").format(value ?? 0);
}

function formatMoney(value: number | null | undefined): string {
  return `${formatNumber(Math.round((value ?? 0) / 10))} تومان`;
}

function formatDate(value: string): string {
  if (!value) return "—";

  return new Date(value).toLocaleDateString("fa-IR");
}

function formatMonth(value: string): string {
  if (!value) return "—";

  const date = new Date(`${value.slice(0, 7)}-01T00:00:00`);

  return date.toLocaleDateString("fa-IR", {
    year: "numeric",
    month: "long",
  });
}

function formatRole(role: string): string {
  if (role === "admin") return "مدیر سیستم";
  if (role === "sales") return "کارشناس فروش";
  if (role === "analyst") return "تحلیلگر";

  return role;
}

function formatError(error: unknown): string {
  if (error instanceof Error) return error.message;
  return "خطایی در ارتباط با سرور رخ داد.";
}

function LoginScreen({
  onLogin,
}: {
  onLogin: (username: string, password: string) => Promise<void>;
}) {
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();

    setError("");
    setLoading(true);

    try {
      await onLogin(username, password);
    } catch (err) {
      setError(formatError(err));
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="login-screen">
      <div className="login-card">
        <div className="login-brand">
          <div className="brand-icon">
            <Sparkles size={28} />
          </div>
          <h1>Enterprise AI</h1>
          <p>سامانه هوشمند تحلیل و مدیریت فروش</p>
        </div>

        <div className="login-heading">
          <h2>ورود به حساب کاربری</h2>
          <p>برای ادامه، اطلاعات حساب خود را وارد کنید.</p>
        </div>

        <form onSubmit={handleSubmit} className="login-form">
          <label htmlFor="username">نام کاربری</label>
          <input
            id="username"
            type="text"
            value={username}
            onChange={(event) => setUsername(event.target.value)}
            placeholder="نام کاربری خود را وارد کنید"
            autoComplete="username"
            required
          />

          <label htmlFor="password">رمز عبور</label>
          <input
            id="password"
            type="password"
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            placeholder="رمز عبور"
            autoComplete="current-password"
            required
          />

          {error && (
            <div className="error-message">
              <AlertCircle size={17} />
              <span>{error}</span>
            </div>
          )}

          <button type="submit" disabled={loading}>
            {loading ? "در حال ورود..." : "ورود به سامانه"}
          </button>
        </form>

        <div className="login-footer">
          <ShieldCheck size={16} />
          <span>ورود امن با احراز هویت سامانه</span>
        </div>
      </div>
    </div>
  );
}

function StatCard({
  title,
  value,
  description,
  icon: Icon,
  color,
  tone,
}: {
  title: string;
  value: string;
  description: string;
  icon: typeof Wallet;
  color: string;
  tone?: "orange" | "mint" | "gold" | "purple";
}) {
  return (
    <div className="stat-card">
      <div className="stat-card-top">
        <div>
          <p className="stat-title">{title}</p>
          <h2 className="stat-value">{value}</h2>
        </div>

        <div
          className={tone ? `stat-icon ${tone}` : "stat-icon"}
          style={tone ? undefined : { color }}
        >
          <Icon size={20} />
        </div>
      </div>

      <p className="stat-description">{description}</p>
    </div>
  );
}

function EmptyState({
  title,
  description,
}: {
  title: string;
  description: string;
}) {
  return (
    <div className="empty-state">
      <div className="empty-state-icon">
        <AlertCircle size={25} />
      </div>
      <h3>{title}</h3>
      <p>{description}</p>
    </div>
  );
}

function App() {
  const [user, setUser] = useState<User | null>(null);
  const isAdmin = user?.role?.toLowerCase() === "admin";
  const [checkingSession, setCheckingSession] = useState(true);
  const [activePage, setActivePage] = useState<Page>("dashboard");
  const [sidebarOpen, setSidebarOpen] = useState(false);

  const [salesStartDate, setSalesStartDate] = useState(yearStartISO());
  const [salesEndDate, setSalesEndDate] = useState(todayISO());

  const [netSales, setNetSales] = useState<number | null>(null);
  const [activeCustomers, setActiveCustomers] = useState<number | null>(null);
  const [topServices, setTopServices] = useState<TopService[]>([]);
  const [salesLoading, setSalesLoading] = useState(false);
  const [salesError, setSalesError] = useState("");

  const [overdueCustomers, setOverdueCustomers] = useState<
    OverdueCustomer[]
  >([]);
  const [overdueLoading, setOverdueLoading] = useState(false);
  const [overdueError, setOverdueError] = useState("");
  const [overduePage, setOverduePage] = useState(1);

  const overduePageSize = 10;

  const [firstMonth, setFirstMonth] = useState(previousMonthISO());
  const [secondMonth, setSecondMonth] = useState(currentMonthISO());
  const [monthlyComparison, setMonthlyComparison] = useState<{
    first_month: string;
    first_sales_rial: number;
    second_month: string;
    second_sales_rial: number;
    difference_rial: number;
    percentage_change: number | null;
    explanation: string | null;
  } | null>(null);

  const [comparisonLoading, setComparisonLoading] = useState(false);
  const [comparisonError, setComparisonError] = useState("");

  const [chatInput, setChatInput] = useState("");
  const [chatMessages, setChatMessages] = useState<ConversationMessage[]>([]);
  const [conversationId, setConversationId] = useState<string | null>(null);
  const [chatLoading, setChatLoading] = useState(false);
  const [chatError, setChatError] = useState("");

  const [historyLoading, setHistoryLoading] = useState(false);
  const [historyError, setHistoryError] = useState("");
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [conversationsLoading, setConversationsLoading] = useState(false);
  const [conversationsError, setConversationsError] = useState("");

  const [refreshKey, setRefreshKey] = useState(0);
  const [noticeOpen, setNoticeOpen] = useState(false);
  const [toast, setToast] = useState<{
    title: string;
    message: string;
  } | null>(null);

  // Users
  const [users, setUsers] = useState<UserDetail[]>([]);
  const [usersLoading, setUsersLoading] = useState(false);
  const [usersError, setUsersError] = useState("");
  const [selectedUserId, setSelectedUserId] = useState<number | null>(null);
  const [selectedUser, setSelectedUser] = useState<UserDetail | null>(null);
  const [userDetailLoading, setUserDetailLoading] = useState(false);

  // Branches
  const [branches, setBranches] = useState<Branch[]>([]);
  const [branchesLoading, setBranchesLoading] = useState(false);
  const [branchesError, setBranchesError] = useState("");
  const [selectedBranchName, setSelectedBranchName] = useState<string | null>(null);
  const [selectedBranch, setSelectedBranch] = useState<BranchDetail | null>(null);
  const [branchDetailLoading, setBranchDetailLoading] = useState(false);







  // Load users list
  useEffect(() => {
    if (!user || activePage !== "users") return;

    let cancelled = false;

    async function loadUsers() {
      setUsersLoading(true);
      setUsersError("");

      try {
        const result = await getUsers();

        if (!cancelled) {
          setUsers(result.items ?? []);
        }
      } catch (error) {
        if (!cancelled) {
          setUsers([]);
          setUsersError(formatError(error));
        }
      } finally {
        if (!cancelled) {
          setUsersLoading(false);
        }
      }
    }

    loadUsers();

    return () => {
      cancelled = true;
    };
  }, [user, activePage, refreshKey]);
  // Load selected user details
  useEffect(() => {
    if (!user || activePage !== "users" || selectedUserId === null) {
      setSelectedUser(null);
      return;
    }

    let cancelled = false;

    async function loadUserDetail() {
      setUserDetailLoading(true);
      setUsersError("");

      try {
        const result = await getUserDetail(selectedUserId!);

        if (!cancelled) {
          setSelectedUser(result);
        }
      } catch (error) {
        if (!cancelled) {
          setSelectedUser(null);
          setUsersError(formatError(error));
        }
      } finally {
        if (!cancelled) {
          setUserDetailLoading(false);
        }
      }
    }

    loadUserDetail();

    return () => {
      cancelled = true;
    };
  }, [user, activePage, selectedUserId]);

  // Load branches list
  useEffect(() => {
    if (!user || activePage !== "branches") return;

    let cancelled = false;

    async function loadBranches() {
      setBranchesLoading(true);
      setBranchesError("");

      try {
        const result = await getBranches();

        if (!cancelled) {
          setBranches(result.items ?? []);
        }
      } catch (error) {
        if (!cancelled) {
          setBranches([]);
          setBranchesError(formatError(error));
        }
      } finally {
        if (!cancelled) {
          setBranchesLoading(false);
        }
      }
    }

    loadBranches();

    return () => {
      cancelled = true;
    };
  }, [user, activePage, refreshKey]);
  // Load selected branch details and its users
  useEffect(() => {
    if (!user || activePage !== "branches" || selectedBranchName === null) {
      setSelectedBranch(null);
      return;
    }

    let cancelled = false;

    async function loadBranchDetail() {
      setBranchDetailLoading(true);
      setBranchesError("");

      try {
        const result = await getBranchDetail(selectedBranchName!);

        if (!cancelled) {
          setSelectedBranch(result);
        }
      } catch (error) {
        if (!cancelled) {
          setSelectedBranch(null);
          setBranchesError(formatError(error));
        }
      } finally {
        if (!cancelled) {
          setBranchDetailLoading(false);
        }
      }
    }

    loadBranchDetail();

    return () => {
      cancelled = true;
    };
  }, [user, activePage, selectedBranchName]);


  useEffect(() => {
    if (!toast) return;

    const timer = window.setTimeout(() => setToast(null), 3200);
    return () => window.clearTimeout(timer);
  }, [toast]);

  useEffect(() => {
    let cancelled = false;

    async function restoreSession() {
      try {
        const currentUser = await getCurrentUser();

        if (!cancelled) {
          setUser(currentUser);
        }
      } catch {
        logout();

        if (!cancelled) {
          setUser(null);
        }
      } finally {
        if (!cancelled) {
          setCheckingSession(false);
        }
      }
    }

    restoreSession();

    return () => {
      cancelled = true;
    };
  }, []);

  async function handleLogin(username: string, password: string) {
    const response = await login(username, password);
    setUser(response.user);
    setActivePage("dashboard");
  }

  function handleLogout() {
    logout();

    setUser(null);
    setActivePage("dashboard");

    setChatInput("");
    setChatMessages([]);
    setConversationId(null);

    setConversations([]);
    setConversationsError("");
    setConversationsLoading(false);

    setChatError("");
    setHistoryError("");
  }
  useEffect(() => {
    if (!user) return;

    let cancelled = false;

    async function loadSales() {
      setSalesLoading(true);
      setSalesError("");

      const [salesResult, servicesResult] = await Promise.allSettled([
        getNetSales(salesStartDate, salesEndDate),
        getTopServices(salesStartDate, salesEndDate),
      ]);

      if (cancelled) return;

      if (salesResult.status === "fulfilled") {
        setNetSales(salesResult.value.net_sales_rial);
      } else {
        setNetSales(null);
        setSalesError(formatError(salesResult.reason));
      }

      if (servicesResult.status === "fulfilled") {
        setTopServices(servicesResult.value.items ?? []);
      } else {
        setTopServices([]);
        setSalesError((previous) =>
          previous
            ? `${previous} | ${formatError(servicesResult.reason)}`
            : formatError(servicesResult.reason),
        );
      }

      setSalesLoading(false);
    }

    loadSales();

    return () => {
      cancelled = true;
    };
  }, [user, salesStartDate, salesEndDate, refreshKey]);

  useEffect(() => {
    if (!user) return;

    let cancelled = false;

    async function loadCustomerReports() {
      setOverdueLoading(true);
      setOverdueError("");
      setOverduePage(1);

      const [activeResult, overdueResult] = await Promise.allSettled([
        getActiveCustomers(todayISO()),
        getOverdueBalances(todayISO()),
      ]);

      if (cancelled) return;

      if (activeResult.status === "fulfilled") {
        setActiveCustomers(
          activeResult.value.active_customer_count,
        );
      } else {
        setActiveCustomers(null);
      }

      if (overdueResult.status === "fulfilled") {
        setOverdueCustomers(overdueResult.value.items ?? []);
      } else {
        setOverdueCustomers([]);
        setOverdueError(formatError(overdueResult.reason));
      }

      setOverdueLoading(false);
    }

    loadCustomerReports();

    return () => {
      cancelled = true;
    };
  }, [user, refreshKey]);

  useEffect(() => {
    if (!user) return;

    let cancelled = false;

    async function loadComparison() {
      setComparisonLoading(true);
      setComparisonError("");

      try {
        const result = await getMonthlyComparison(
          monthToApiDate(firstMonth),
          monthToApiDate(secondMonth),
        );

        if (!cancelled) {
          setMonthlyComparison(result);
        }
      } catch (error) {
        if (!cancelled) {
          setMonthlyComparison(null);
          setComparisonError(formatError(error));
        }
      } finally {
        if (!cancelled) {
          setComparisonLoading(false);
        }
      }
    }

    loadComparison();

    return () => {
      cancelled = true;
    };
  }, [user, firstMonth, secondMonth, refreshKey]);

  const totalOverduePages = Math.max(
    1,
    Math.ceil(overdueCustomers.length / overduePageSize),
  );

  const paginatedOverdueCustomers = useMemo(() => {
    const start = (overduePage - 1) * overduePageSize;

    return overdueCustomers.slice(start, start + overduePageSize);
  }, [overdueCustomers, overduePage]);

  async function loadConversations() {
    setConversationsLoading(true);
    setConversationsError("");

    try {
      const result = await getConversations();
      setConversations(result.items ?? []);
    } catch (error) {
      setConversationsError(formatError(error));
    } finally {
      setConversationsLoading(false);
    }
  }
useEffect(() => {
  if (!user) {
    setConversations([]);
    setConversationsError("");
    return;
  }

  let cancelled = false;

  async function loadInitialConversations() {
    setConversationsLoading(true);
    setConversationsError("");

    try {
      const result = await getConversations();

      if (!cancelled) {
        setConversations(result.items ?? []);
      }
    } catch (error) {
      if (!cancelled) {
        setConversations([]);
        setConversationsError(formatError(error));
      }
    } finally {
      if (!cancelled) {
        setConversationsLoading(false);
      }
    }
  }

  loadInitialConversations();

  return () => {
    cancelled = true;
  };
}, [user]);
async function selectConversation(id: string) {
  if (chatLoading || historyLoading) return;

  setConversationId(id);
  setChatMessages([]);
  setChatError("");
  setHistoryError("");
  setHistoryLoading(true);

  try {
    const result = await getConversationHistory(id);

    setChatMessages(result.messages ?? []);
  } catch (error) {
    setHistoryError(formatError(error));
  } finally {
    setHistoryLoading(false);
  }
}



  async function handleSendMessage(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();

    const message = chatInput.trim();

    if (!message || chatLoading) return;

    setChatError("");
    setChatLoading(true);
    setChatInput("");

    const temporaryMessage: ConversationMessage = {
      id: Date.now(),
      role: "user",
      content: message,
      tool_name: null,
      tool_call_id: null,
      tool_calls: null,
      tool_result: null,
      model: null,
      created_at: new Date().toISOString(),
    };

    setChatMessages((previous) => [...previous, temporaryMessage]);

    try {
      const response = await sendAssistantMessage(
        message,
        conversationId,
      );

      setConversationId(response.conversation_id);

      const assistantMessage: ConversationMessage = {
        id: response.message_id,
        role: "assistant",
        content: response.answer,
        tool_name: null,
        tool_call_id: null,
        tool_calls: null,
        tool_result: null,
        model: response.model,
        created_at: new Date().toISOString(),
      };

      setChatMessages((previous) => [
        ...previous,
        assistantMessage,
      ]);

      setHistoryError("");
      await loadConversations();
    } catch (error) {
      setChatError(formatError(error));
      setChatInput(message);
    } finally {
      setChatLoading(false);
    }
  }

  async function loadConversationHistory() {
    if (!conversationId) {
      setHistoryError("هنوز مکالمه‌ای در این نشست ایجاد نشده است.");
      return;
    }

    setHistoryLoading(true);
    setHistoryError("");

    try {
      const result = await getConversationHistory(conversationId);
      setChatMessages(result.messages ?? []);
    } catch (error) {
      setHistoryError(formatError(error));
    } finally {
      setHistoryLoading(false);
    }
  }

  function startNewConversation() {
    setConversationId(null);
    setChatMessages([]);
    setChatInput("");
    setChatError("");
    setHistoryError("");
  }
  function navigate(page: Page) {
    if (!isAdmin && (page === "users" || page === "branches")) {
      setActivePage("dashboard");
      setSidebarOpen(false);
      setNoticeOpen(false);
      return;
    }

    setActivePage(page);
    setSidebarOpen(false);
    setNoticeOpen(false);
  }
  useEffect(() => {
    if (!isAdmin && (activePage === "users" || activePage === "branches")) {
      setActivePage("dashboard");
    }
  }, [isAdmin, activePage]);
  function refreshReports() {
    setRefreshKey((value) => value + 1);
    setNoticeOpen(false);
    setToast({
      title: "گزارش‌ها به‌روز شد",
      message: "آخرین اطلاعات فروش دوباره دریافت شد.",
    });
  }

  const pageTitle =
    navigation.find((item) => item.id === activePage)?.label ??
    "داشبورد";

  const totalTopServices = topServices.reduce(
    (sum, item) => sum + item.net_sales_rial,
    0,
  );

  const isPositive =
    monthlyComparison !== null &&
    monthlyComparison.difference_rial >= 0;

  if (checkingSession) {
    return (
      <div className="loading-screen">
        <RefreshCw className="spin" size={30} />
        <p>در حال بررسی نشست کاربری...</p>
      </div>
    );
  }

  if (!user) {
    return <LoginScreen onLogin={handleLogin} />;
  }

  return (
    <div className="app-shell" dir="rtl">
      {sidebarOpen && (
        <div
          className="sidebar-overlay"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      <aside className={`sidebar ${sidebarOpen ? "sidebar-open" : ""}`}>
        <div className="brand">
          <div className="brand-icon">
            <Sparkles size={25} />
          </div>

          <div>
            <h2>Enterprise AI</h2>
            <span>Sales Intelligence</span>
          </div>

          <button
            className="mobile-close"
            onClick={() => setSidebarOpen(false)}
            aria-label="بستن منو"
          >
            <X size={20} />
          </button>
        </div>

        <div className="navigation-heading">منوی اصلی</div>

        <nav className="navigation">
          {navigation
            .filter((item) =>
              isAdmin
                ? true
                : item.id !== "users" && item.id !== "branches"
            )
            .map((item) => {
              const Icon = item.icon;

              return (
                <button
                  key={item.id}
                  className={`nav-item ${
                    activePage === item.id ? "active" : ""
                  }`}
                  onClick={() => navigate(item.id)}
                >
                  <Icon size={20} />
                  <span>{item.label}</span>
                </button>
              );
            })}
        </nav>

        <div className="sidebar-bottom">
          <div className="profile">
            <div className="profile-avatar">
              <UserCircle size={30} />
            </div>

            <div className="profile-info">
              <strong>{user.full_name}</strong>
              <span>{formatRole(user.role)}</span>
              <span>{user.branch || "همه شعب"}</span>
            </div>
          </div>

          <button className="logout-button" onClick={handleLogout}>
            <LogOut size={18} />
            <span>خروج از حساب</span>
          </button>
        </div>
      </aside>

      <div className="workspace">
        <header className="topbar">
          <div className="topbar-right">
            <button
              className="mobile-menu"
              onClick={() => setSidebarOpen(true)}
              aria-label="باز کردن منو"
            >
              <Menu size={23} />
            </button>

            <div>
              <div className="breadcrumb">سامانه / {pageTitle}</div>
              <h1>{pageTitle}</h1>
            </div>
          </div>

          <div className="topbar-left">
            <div className="topbar-date">
              <CalendarDays size={17} />
              <span>{formatDate(todayISO())}</span>
            </div>

            <div className="notice-wrap">
              <button
                className="notification-button"
                title="اعلان‌ها"
                aria-expanded={noticeOpen}
                onClick={() => setNoticeOpen((open) => !open)}
              >
                <Bell size={20} />
              </button>

              {noticeOpen && (
                <>
                  <button
                    className="notice-backdrop"
                    aria-label="بستن اعلان‌ها"
                    onClick={() => setNoticeOpen(false)}
                  />
                  <div className="notice-pop" role="dialog">
                    <div className="notice-pop-head">
                      <Bell size={16} />
                      <strong>اعلان‌ها</strong>
                    </div>
                    <p>در حال حاضر اعلان جدیدی وجود ندارد.</p>
                  </div>
                </>
              )}
            </div>
          </div>
        </header>

        {toast && (
          <div className="toast" role="status">
            <div className="toast-icon">
              <Check size={16} />
            </div>
            <div>
              <strong>{toast.title}</strong>
              <p>{toast.message}</p>
            </div>
            <button onClick={() => setToast(null)} aria-label="بستن">
              ×
            </button>
          </div>
        )}

        <main className="main-content">

          {activePage === "dashboard" && (
            <div className="page-content dashboard-page" lang="fa-IR" dir="rtl">
              <div className="welcome-section">
                <div>
                  <h1>سلام، {user.full_name}</h1>
                  <p>خلاصه فروش، خدمات پرفروش و مانده بدهی مشتریان.</p>
                </div>

                <button
                  className="refresh-button"
                  onClick={refreshReports}
                  disabled={salesLoading || overdueLoading || comparisonLoading}
                >
                  <RefreshCw
                    size={17}
                    className={
                      salesLoading || overdueLoading || comparisonLoading
                        ? "spin"
                        : undefined
                    }
                  />
                  به‌روزرسانی
                </button>
              </div>

              <section className="panel filter-panel">
                <div className="filter-heading">
                  <div>
                    <h2>بازه گزارش فروش</h2>
                    <p>فروش خالص و خدمات پرفروش با همین بازه محاسبه می‌شوند.</p>
                  </div>
                  <CalendarDays size={19} />
                </div>

                <div className="filter-controls">
                  <label>
                    از تاریخ
                    <input
                      type="date"
                      value={salesStartDate}
                      max={salesEndDate}
                      onChange={(event) =>
                        setSalesStartDate(event.target.value)
                      }
                    />
                  </label>

                  <label>
                    تا تاریخ
                    <input
                      type="date"
                      value={salesEndDate}
                      min={salesStartDate}
                      max={todayISO()}
                      onChange={(event) =>
                        setSalesEndDate(event.target.value)
                      }
                    />
                  </label>
                </div>
              </section>

              {salesError && (
                <div className="report-error">
                  <AlertCircle size={17} />
                  <span>{salesError}</span>
                </div>
              )}

              <section className="stats-grid">
                <StatCard
                  title="فروش خالص"
                  value={
                    salesLoading
                      ? "..."
                      : netSales === null
                        ? "—"
                        : formatMoney(netSales)
                  }
                  description="بر اساس بازه زمانی انتخاب‌شده"
                  icon={Wallet}
                  color="#ff8f11"
                  tone="orange"
                />

                <StatCard
                  title="مشتریان فعال"
                  value={
                    activeCustomers === null
                      ? "—"
                      : formatNumber(activeCustomers)
                  }
                  description="مشتریان فعال در ۹۰ روز گذشته"
                  icon={Users}
                  color="#43a99b"
                  tone="mint"
                />

                <StatCard
                  title="خدمات پرفروش"
                  value={formatNumber(topServices.length)}
                  description="تعداد خدمات دارای فروش در بازه"
                  icon={TrendingUp}
                  color="#8c75c7"
                  tone="purple"
                />
              </section>

              <section className="dashboard-grid">
                <div className="panel services-panel">
                  <div className="panel-header">
                    <div>
                      <h2>خدمات پرفروش</h2>
                      <p>بر اساس میزان فروش خالص</p>
                    </div>
                    <ChartNoAxesCombined size={21} />
                  </div>

                  {salesLoading ? (
                    <div className="report-loading">در حال دریافت اطلاعات...</div>
                  ) : topServices.length === 0 ? (
                    <EmptyState
                      title="اطلاعاتی موجود نیست"
                      description="برای بازه انتخاب‌شده داده‌ای از API دریافت نشد."
                    />
                  ) : (
                    <div className="service-chart">
                      {topServices.map((service, index) => {
                        const maxServiceSales = Math.max(
                          ...topServices.map((item) => item.net_sales_rial),
                          1,
                        );
                        const percentage =
                          (service.net_sales_rial / maxServiceSales) * 100;

                        return (
                          <div className="service-chart-row" key={service.service_id}>
                            <div className="service-chart-label">
                              <strong>
                                {formatNumber(index + 1)}. {service.service_name}
                              </strong>
                              <span>{formatMoney(service.net_sales_rial)}</span>
                            </div>

                            <div className="service-bar-track">
                              <div
                                className="service-bar"
                                style={{
                                  width: `${Math.max(Math.min(percentage, 100), 3)}%`,
                                }}
                              />
                            </div>
                          </div>
                        );
                      })}
                    </div>
                  )}
                </div>

                <div className="panel comparison-panel">
                  <div className="panel-header">
                    <div>
                      <h2>مقایسه فروش ماهانه</h2>
                      <p>مقایسه دو ماه انتخاب‌شده</p>
                    </div>
                    <TrendingUp size={21} />
                  </div>

                  <div className="comparison-filters">
                    <label>
                      ماه اول
                      <input
                        type="month"
                        value={firstMonth}
                        onChange={(event) =>
                          setFirstMonth(event.target.value)
                        }
                      />
                    </label>

                    <label>
                      ماه دوم
                      <input
                        type="month"
                        value={secondMonth}
                        onChange={(event) =>
                          setSecondMonth(event.target.value)
                        }
                      />
                    </label>
                  </div>

                  {comparisonLoading ? (
                    <div className="report-loading">در حال مقایسه...</div>
                  ) : comparisonError ? (
                    <EmptyState
                      title="خطا در دریافت گزارش"
                      description={comparisonError}
                    />
                  ) : monthlyComparison ? (
                    <>
                      <div className="comparison-cards">
                        <div className="comparison-item">
                          <span>{formatMonth(monthlyComparison.first_month)}</span>
                          <strong>
                            {formatMoney(monthlyComparison.first_sales_rial)}
                          </strong>
                          <small>ماه اول</small>
                        </div>

                        <div className="comparison-item">
                          <span>{formatMonth(monthlyComparison.second_month)}</span>
                          <strong>
                            {formatMoney(monthlyComparison.second_sales_rial)}
                          </strong>
                          <small>ماه دوم</small>
                        </div>

                        <div className="comparison-item difference-item">
                          <span className={isPositive ? "delta-up" : "delta-down"}>
                            {isPositive ? (
                              <TrendingUp size={16} />
                            ) : (
                              <TrendingDown size={16} />
                            )}
                            {isPositive ? "افزایش فروش" : "کاهش فروش"}
                          </span>
                          <strong className={isPositive ? "delta-up" : "delta-down"}>
                            {monthlyComparison.percentage_change === null
                              ? "—"
                              : `${formatNumber(
                                  Math.abs(monthlyComparison.percentage_change),
                                )}٪`}
                          </strong>
                          <small>
                            {formatMoney(
                              Math.abs(monthlyComparison.difference_rial),
                            )}
                          </small>
                        </div>
                      </div>

                      <div className="comparison-result">
                        <p>
                          {monthlyComparison.explanation ||
                            "مقایسه بر اساس داده‌های ثبت‌شده در سامانه."}
                        </p>
                      </div>
                    </>
                  ) : (
                    <EmptyState
                      title="گزارشی موجود نیست"
                      description="اطلاعات مقایسه ماهانه در دسترس نیست."
                    />
                  )}
                </div>
              </section>

              <section className="panel overdue-panel">
                <div className="panel-header">
                  <div>
                    <h2>مانده بدهی مشتریان</h2>
                    <p>گزارش مانده‌های سررسیدگذشته</p>
                  </div>

                  <Wallet size={21} />
                </div>

                {overdueLoading ? (
                  <div className="report-loading">در حال دریافت اطلاعات...</div>
                ) : overdueError ? (
                  <EmptyState
                    title="خطا در دریافت اطلاعات"
                    description={overdueError}
                  />
                ) : overdueCustomers.length === 0 ? (
                  <EmptyState
                    title="بدهی معوقی ثبت نشده است"
                    description="در گزارش فعلی اطلاعاتی برای نمایش وجود ندارد."
                  />
                ) : (
                  <>
                    <div className="overdue-summary">
                      <div>
                        <span>تعداد مشتریان</span>
                        <strong>{formatNumber(overdueCustomers.length)}</strong>
                      </div>
                      <div>
                        <span>جمع مانده بدهی</span>
                        <strong>
                          {formatMoney(
                            overdueCustomers.reduce(
                              (sum, customer) =>
                                sum + customer.overdue_balance_rial,
                              0,
                            ),
                          )}
                        </strong>
                      </div>
                    </div>

                    <div className="table-wrapper">
                      <table className="report-table">
                        <thead>
                          <tr>
                            <th>ردیف</th>
                            <th>نام مشتری</th>
                            <th>شناسه مشتری</th>
                            <th>مبلغ بدهی</th>
                          </tr>
                        </thead>

                        <tbody>
                          {paginatedOverdueCustomers.map((customer, index) => (
                            <tr key={customer.customer_id}>
                              <td>
                                {formatNumber(
                                  (overduePage - 1) * overduePageSize +
                                    index +
                                    1,
                                )}
                              </td>
                              <td className="customer-name">
                                {customer.customer_name}
                              </td>
                              <td>{formatNumber(customer.customer_id)}</td>
                              <td className="debt-amount">
                                {formatMoney(customer.overdue_balance_rial)}
                              </td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>

                    {totalOverduePages > 1 && (
                      <div className="pagination">
                        <button
                          className="pagination-button"
                          disabled={overduePage === 1}
                          onClick={() =>
                            setOverduePage((page) => Math.max(1, page - 1))
                          }
                        >
                          <ChevronRight size={17} />
                          صفحه قبل
                        </button>

                        <span className="pagination-info">
                          صفحه {formatNumber(overduePage)} از{" "}
                          {formatNumber(totalOverduePages)}
                        </span>

                        <button
                          className="pagination-button"
                          disabled={overduePage === totalOverduePages}
                          onClick={() =>
                            setOverduePage((page) =>
                              Math.min(totalOverduePages, page + 1),
                            )
                          }
                        >
                          صفحه بعد
                          <ChevronLeft size={17} />
                        </button>
                      </div>
                    )}
                  </>
                )}
              </section>
            </div>
          )}

          {activePage === "analytics" && (
            <div className="page-content">
              <div className="welcome-section">
                <div>
                  <h2>تحلیل فروش</h2>
                  <p>
                    گزارش‌های فروش و عملکرد خدمات را بررسی کنید.
                  </p>
                </div>
              </div>

              <section className="filter-panel">
                <div className="section-heading">
                  <CalendarDays size={19} />
                  <h3>فیلتر گزارش</h3>
                </div>

                <div className="filter-fields">
                  <label>
                    از تاریخ
                    <input
                      type="date"
                      value={salesStartDate}
                      max={salesEndDate}
                      onChange={(event) =>
                        setSalesStartDate(event.target.value)
                      }
                    />
                  </label>

                  <label>
                    تا تاریخ
                    <input
                      type="date"
                      value={salesEndDate}
                      min={salesStartDate}
                      max={todayISO()}
                      onChange={(event) =>
                        setSalesEndDate(event.target.value)
                      }
                    />
                  </label>
                </div>
              </section>

              {salesError && (
                <div className="error-message">{salesError}</div>
              )}

              <section className="stats-grid">
                <StatCard
                  title="فروش خالص"
                  value={
                    netSales === null ? "—" : formatMoney(netSales)
                  }
                  description="فروش در بازه انتخاب‌شده"
                  icon={Wallet}
                  color="#ff8f11"
                />

                <StatCard
                  title="تعداد خدمات"
                  value={formatNumber(topServices.length)}
                  description="خدمات دارای فروش"
                  icon={ChartNoAxesCombined}
                  color="#8c75c7"
                />

                <StatCard
                  title="مشتریان فعال"
                  value={
                    activeCustomers === null
                      ? "—"
                      : formatNumber(activeCustomers)
                  }
                  description="بر اساس گزارش ۹۰ روزه"
                  icon={Users}
                  color="#43a99b"
                />
              </section>

              <section className="panel">
                <div className="panel-header">
                  <div>
                    <h3>جزئیات خدمات</h3>
                    <p>رتبه‌بندی بر اساس فروش خالص</p>
                  </div>
                </div>

                {salesLoading ? (
                  <div className="panel-loading">در حال دریافت اطلاعات...</div>
                ) : topServices.length === 0 ? (
                  <EmptyState
                    title="اطلاعاتی وجود ندارد"
                    description="برای این بازه داده‌ای از سرور دریافت نشده است."
                  />
                ) : (
                  <div className="table-responsive">
                    <table className="data-table">
                      <thead>
                        <tr>
                          <th>ردیف</th>
                          <th>نام خدمت</th>
                          <th>شناسه خدمت</th>
                          <th>فروش خالص</th>
                          <th>سهم از فروش خدمات</th>
                        </tr>
                      </thead>
                      <tbody>
                        {topServices.map((service, index) => (
                          <tr key={service.service_id}>
                            <td>{formatNumber(index + 1)}</td>
                            <td>{service.service_name}</td>
                            <td>{formatNumber(service.service_id)}</td>
                            <td>{formatMoney(service.net_sales_rial)}</td>
                            <td>
                              {totalTopServices
                                ? formatNumber(
                                    Math.round(
                                      (service.net_sales_rial /
                                        totalTopServices) *
                                        100,
                                    ),
                                  ) + "٪"
                                : "—"}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
              </section>

              <section className="panel">
                <div className="panel-header">
                  <div>
                    <h3>مقایسه ماهانه</h3>
                    <p>مقایسه فروش دو ماه</p>
                  </div>
                </div>

                <div className="comparison-filters">
                  <label>
                    ماه اول
                    <input
                      type="month"
                      value={firstMonth}
                      onChange={(event) => setFirstMonth(event.target.value)}
                    />
                  </label>

                  <label>
                    ماه دوم
                    <input
                      type="month"
                      value={secondMonth}
                      onChange={(event) => setSecondMonth(event.target.value)}
                    />
                  </label>
                </div>

                {comparisonLoading ? (
                  <div className="panel-loading">در حال دریافت گزارش...</div>
                ) : comparisonError ? (
                  <EmptyState
                    title="خطا در دریافت گزارش"
                    description={comparisonError}
                  />
                ) : monthlyComparison ? (
                  <div className="comparison-result">
                    <div className="comparison-row">
                      <span>{formatMonth(monthlyComparison.first_month)}</span>
                      <strong>
                        {formatMoney(monthlyComparison.first_sales_rial)}
                      </strong>
                    </div>
                    <div className="comparison-row">
                      <span>{formatMonth(monthlyComparison.second_month)}</span>
                      <strong>
                        {formatMoney(monthlyComparison.second_sales_rial)}
                      </strong>
                    </div>
                    <div className="comparison-row">
                      <span>اختلاف فروش</span>
                      <strong>
                        {formatMoney(
                          Math.abs(monthlyComparison.difference_rial),
                        )}
                      </strong>
                    </div>
                    <p className="comparison-explanation">
                      {monthlyComparison.explanation || "—"}
                    </p>
                  </div>
                ) : (
                  <EmptyState
                    title="اطلاعاتی موجود نیست"
                    description="داده مقایسه ماهانه در دسترس نیست."
                  />
                )}
              </section>
            </div>
          )}

          {activePage === "assistant" && (
            <div className="page-content">
              <div className="welcome-section">
                <div>
                  <h2>دستیار هوشمند فروش</h2>
                  <p>
                    سؤال خود را درباره فروش، مشتریان و اطلاعات سامانه بپرسید.
                  </p>
                </div>

                <button
                  className="refresh-button"
                  onClick={startNewConversation}
                >
                  <Plus size={17} />
                  مکالمه جدید
                </button>
              </div>

              <section className="panel chat-panel">
              <div className="assistant-layout">
                <aside className="conversation-sidebar">
                  <div className="conversation-sidebar-header">
                    <h3>مکالمات قبلی</h3>

                    <button
                      className="new-conversation-button"
                      onClick={startNewConversation}
                      disabled={chatLoading}
                    >
                      <Plus size={16} />
                      مکالمه جدید
                    </button>
                  </div>

                  {conversationsError && (
                    <div className="error-message">
                      {conversationsError}
                    </div>
                  )}

                  {conversationsLoading ? (
                    <p className="conversation-loading">
                      در حال دریافت مکالمات...
                    </p>
                  ) : conversations.length === 0 ? (
                    <p className="conversation-empty">
                      هنوز مکالمه‌ای ثبت نشده است.
                    </p>
                  ) : (
                    <div className="conversation-items">
                      {conversations.map((conversation) => (
                        <button
                          key={conversation.id}
                          type="button"
                          className={`conversation-item ${
                            conversationId === conversation.id
                              ? "active"
                              : ""
                          }`}
                          onClick={() =>
                            selectConversation(conversation.id)
                          }
                          disabled={chatLoading || historyLoading}
                        >
                          <MessageSquare size={17} />

                          <span className="conversation-item-text">
                            <strong>
                              {conversation.title || "مکالمه بدون عنوان"}
                            </strong>

                            <small>
                              {formatDate(conversation.updated_at)}
                            </small>
                          </span>
                        </button>
                      ))}
                    </div>
                  )}
                </aside>
                <div className="assistant-chat-main">



                <div className="panel-header">
                  <div className="chat-assistant-title">
                    <div className="chat-avatar">
                      <Bot size={23} />
                    </div>
                    <div>
                      <h3>دستیار هوشمند</h3>
                      <p>متصل به سرویس هوش مصنوعی سامانه</p>
                    </div>
                  </div>

                  <button
                    className="refresh-button"
                    onClick={loadConversationHistory}
                    disabled={!conversationId || historyLoading}
                  >
                    <RefreshCw size={16} />
                    بازیابی تاریخچه
                  </button>
                </div>

                {historyError && (
                  <div className="error-message">{historyError}</div>
                )}

                <div className="chat-messages">
                  {chatMessages.length === 0 && !historyLoading && (
                    <div className="chat-welcome">
                      <div className="chat-avatar large">
                        <Sparkles size={30} />
                      </div>
                      <h3>چطور می‌توانم کمک کنم؟</h3>
                      <p>
                        سؤال خود را بنویسید تا دستیار هوشمند به آن پاسخ دهد.
                      </p>
                    </div>
                  )}


                  {chatMessages
                    .filter((message) => message.content?.trim())
                    .map((message) => (
                    <div
                      key={message.id}
                      className={`chat-message ${
                        message.role === "user" ? "user-message" : "ai-message"
                      }`}
                    >
                      <div className="message-avatar">
                        {message.role === "user" ? (
                          <UserCircle size={21} />
                        ) : (
                          <Bot size={21} />
                        )}
                      </div>

                      <div className="message-content">
                        <span className="message-role">
                          {message.role === "user" ? "شما" : "دستیار هوشمند"}
                        </span>
                        <p>{message.content || "محتوایی برای نمایش وجود ندارد."}</p>
                        <span className="message-time">
                          {formatDate(message.created_at)}
                        </span>
                      </div>
                    </div>
                  ))}

                  {chatLoading && (
                    <div className="chat-message ai-message">
                      <div className="message-avatar">
                        <Bot size={21} />
                      </div>
                      <div className="message-content">
                        <span className="message-role">دستیار هوشمند</span>
                        <p>در حال پردازش درخواست شما...</p>
                      </div>
                    </div>
                  )}
                </div>

                {chatError && (
                  <div className="error-message">
                    <AlertCircle size={17} />
                    {chatError}
                  </div>
                )}

                <form className="chat-input-form" onSubmit={handleSendMessage}>
                  <input
                    value={chatInput}
                    onChange={(event) => setChatInput(event.target.value)}
                    placeholder="سؤال خود را اینجا بنویسید..."
                    disabled={chatLoading}
                  />

                  <button
                    type="submit"
                    disabled={chatLoading || !chatInput.trim()}
                    aria-label="ارسال پیام"
                  >
                    <Send size={19} />
                    ارسال
                  </button>
                </form>

                <p className="chat-disclaimer">
                  پاسخ‌ها بر اساس دسترسی‌ها و اطلاعات مجاز حساب کاربری شما
                  تولید می‌شوند.
                </p>

                </div>
              </div>
              </section>
            </div>
          )}


          {activePage === "users" && (
                      <div className="page-content">
                        <div className="welcome-section">
                          <div>
                            <h2>کاربران سامانه</h2>
                            <p>مشاهده فهرست کاربران، اطلاعات حساب و شعبه محل فعالیت</p>
                          </div>

                          <button
                            className="refresh-button"
                            onClick={() => {
                              setSelectedUserId(null);
                              setSelectedUser(null);
                              setUsersError("");
                              setActivePage("users");
                              setRefreshKey((value) => value + 1);
                            }}
                            disabled={usersLoading}
                          >
                            <RefreshCw
                              size={17}
                              className={usersLoading ? "spin" : undefined}
                            />
                            به‌روزرسانی
                          </button>
                        </div>

                        {usersError && (
                          <div className="report-error">
                            <AlertCircle size={17} />
                            <span>{usersError}</span>
                          </div>
                        )}

                        {selectedUserId !== null ? (
                          <section className="panel">
                            <div className="panel-header">
                              <div>
                                <h2>جزئیات کاربر</h2>
                                <p>اطلاعات حساب کاربری انتخاب‌شده</p>
                              </div>

                              <button
                                className="refresh-button"
                                onClick={() => {
                                  setSelectedUserId(null);
                                  setSelectedUser(null);
                                  setUsersError("");
                                }}
                              >
                                <ChevronRight size={17} />
                                بازگشت به فهرست
                              </button>
                            </div>

                            {userDetailLoading ? (
                              <div className="report-loading">
                                در حال دریافت اطلاعات کاربر...
                              </div>
                            ) : selectedUser ? (
                              <>
                                <div className="stats-grid">
                                  <StatCard
                                    title="شناسه کاربر"
                                    value={formatNumber(selectedUser.id)}
                                    description="شناسه ثبت‌شده در سامانه"
                                    icon={UserCircle}
                                    color="#8c75c7"
                                  />

                                  <StatCard
                                    title="وضعیت حساب"
                                    value={selectedUser.is_active ? "فعال" : "غیرفعال"}
                                    description="وضعیت دسترسی کاربر"
                                    icon={ShieldCheck}
                                    color={selectedUser.is_active ? "#43a99b" : "#d97757"}
                                  />

                                  <StatCard
                                    title="نقش کاربری"
                                    value={formatRole(selectedUser.role)}
                                    description="سطح دسترسی تعریف‌شده"
                                    icon={Users}
                                    color="#ff8f11"
                                  />
                                </div>

                                <section className="panel">
                                  <div className="panel-header">
                                    <div>
                                      <h3>اطلاعات حساب</h3>
                                      <p>مشخصات ثبت‌شده کاربر</p>
                                    </div>
                                    <UserCircle size={21} />
                                  </div>

                                  <div className="table-wrapper">
                                    <table className="report-table">
                                      <tbody>
                                        <tr>
                                          <th>نام و نام خانوادگی</th>
                                          <td>{selectedUser.full_name}</td>
                                        </tr>
                                        <tr>
                                          <th>نام کاربری</th>
                                          <td>{selectedUser.username}</td>
                                        </tr>
                                        <tr>
                                          <th>شناسه</th>
                                          <td>{formatNumber(selectedUser.id)}</td>
                                        </tr>
                                        <tr>
                                          <th>نقش</th>
                                          <td>{formatRole(selectedUser.role)}</td>
                                        </tr>
                                        <tr>
                                          <th>شعبه</th>
                                          <td>{selectedUser.branch || "بدون شعبه"}</td>
                                        </tr>
                                        <tr>
                                          <th>وضعیت</th>
                                          <td>
                                            {selectedUser.is_active ? "فعال" : "غیرفعال"}
                                          </td>
                                        </tr>
                                        <tr>
                                          <th>تاریخ ایجاد حساب</th>
                                          <td>
                                            {selectedUser.created_at
                                              ? formatDate(selectedUser.created_at)
                                              : "—"}
                                          </td>
                                        </tr>
                                      </tbody>
                                    </table>
                                  </div>
                                </section>
                              </>
                            ) : (
                              <EmptyState
                                title="اطلاعات کاربر دریافت نشد"
                                description="امکان دریافت جزئیات این کاربر وجود ندارد. دوباره تلاش کنید."
                              />
                            )}
                          </section>
                        ) : (
                          <section className="panel">
                            <div className="panel-header">
                              <div>
                                <h2>فهرست کاربران</h2>
                                <p>
                                  تعداد کاربران: {formatNumber(users.length)}
                                </p>
                              </div>
                              <Users size={21} />
                            </div>

                            {usersLoading ? (
                              <div className="report-loading">
                                در حال دریافت فهرست کاربران...
                              </div>
                            ) : users.length === 0 ? (
                              <EmptyState
                                title="کاربری برای نمایش وجود ندارد"
                                description="اطلاعاتی از API کاربران دریافت نشد."
                              />
                            ) : (
                              <div className="table-wrapper">
                                <table className="report-table">
                                  <thead>
                                    <tr>
                                      <th>ردیف</th>
                                      <th>نام و نام خانوادگی</th>
                                      <th>نام کاربری</th>
                                      <th>نقش</th>
                                      <th>شعبه</th>
                                      <th>وضعیت</th>
                                      <th>جزئیات</th>
                                    </tr>
                                  </thead>

                                  <tbody>
                                    {users.map((item, index) => (
                                      <tr key={item.id}>
                                        <td>{formatNumber(index + 1)}</td>
                                        <td className="customer-name">
                                          {item.full_name}
                                        </td>
                                        <td>{item.username}</td>
                                        <td>{formatRole(item.role)}</td>
                                        <td>{item.branch || "—"}</td>
                                        <td>
                                          {item.is_active ? "فعال" : "غیرفعال"}
                                        </td>
                                        <td>
                                          <button
                                            className="pagination-button"
                                            onClick={() => {
                                              setSelectedUserId(item.id);
                                              setSelectedUser(null);
                                              setUsersError("");
                                            }}
                                          >
                                            مشاهده
                                            <ChevronLeft size={16} />
                                          </button>
                                        </td>
                                      </tr>
                                    ))}
                                  </tbody>
                                </table>
                              </div>
                            )}
                          </section>
                        )}
                      </div>
          )}
          {activePage === "branches" && (
            <div className="page-content">
              <div className="welcome-section">
                <div>
                  <h2>شعب سازمان</h2>
                  <p>مشاهده شعب و کاربران وابسته به هر شعبه</p>
                </div>

                <button
                  className="refresh-button"
                  onClick={() => {
                    setSelectedBranchName(null);
                    setSelectedBranch(null);
                    setBranchesError("");
                    setRefreshKey((value) => value + 1);
                  }}
                  disabled={branchesLoading}
                >
                  <RefreshCw
                    size={17}
                    className={branchesLoading ? "spin" : undefined}
                  />
                  به‌روزرسانی
                </button>
              </div>

              {branchesError && (
                <div className="report-error">
                  <AlertCircle size={17} />
                  <span>{branchesError}</span>
                </div>
              )}

              {selectedBranchName !== null ? (
                <section className="panel">
                  <div className="panel-header">
                    <div>
                      <h2>جزئیات شعبه</h2>
                      <p>{selectedBranchName}</p>
                    </div>

                    <button
                      className="refresh-button"
                      onClick={() => {
                        setSelectedBranchName(null);
                        setSelectedBranch(null);
                        setBranchesError("");
                      }}
                    >
                      <ChevronRight size={17} />
                      بازگشت به فهرست شعب
                    </button>
                  </div>

                  {branchDetailLoading ? (
                    <div className="report-loading">
                      در حال دریافت اطلاعات شعبه...
                    </div>
                  ) : selectedBranch ? (
                    <>
                      <section className="stats-grid">
                        <StatCard
                          title="نام شعبه"
                          value={selectedBranch.name}
                          description="نام ثبت‌شده شعبه"
                          icon={Building2}
                          color="#8c75c7"
                        />

                        <StatCard
                          title="تعداد کاربران"
                          value={formatNumber(selectedBranch.user_count)}
                          description="کاربران وابسته به این شعبه"
                          icon={Users}
                          color="#43a99b"
                        />
                      </section>

                      <section className="panel">
                        <div className="panel-header">
                          <div>
                            <h3>کاربران این شعبه</h3>
                            <p>
                              تعداد اعضا:{" "}
                              {formatNumber(selectedBranch.users.length)}
                            </p>
                          </div>
                          <Users size={21} />
                        </div>

                        {selectedBranch.users.length === 0 ? (
                          <EmptyState
                            title="کاربری در این شعبه ثبت نشده است"
                            description="در حال حاضر عضوی برای این شعبه وجود ندارد."
                          />
                        ) : (
                          <div className="table-wrapper">
                            <table className="report-table">
                              <thead>
                                <tr>
                                  <th>ردیف</th>
                                  <th>نام و نام خانوادگی</th>
                                  <th>نام کاربری</th>
                                  <th>نقش</th>
                                  <th>وضعیت</th>
                                  <th>جزئیات</th>
                                </tr>
                              </thead>

                              <tbody>
                                {selectedBranch.users.map((item, index) => (
                                  <tr key={item.id}>
                                    <td>{formatNumber(index + 1)}</td>
                                    <td className="customer-name">
                                      {item.full_name}
                                    </td>
                                    <td>{item.username}</td>
                                    <td>{formatRole(item.role)}</td>
                                    <td>
                                      {item.is_active ? "فعال" : "غیرفعال"}
                                    </td>
                                    <td>
                                      <button
                                        className="pagination-button"
                                        onClick={() => {
                                          setSelectedBranchName(null);
                                          setSelectedBranch(null);
                                          setActivePage("users");
                                          setSelectedUserId(item.id);
                                          setSelectedUser(null);
                                        }}
                                      >
                                        مشاهده کاربر
                                        <ChevronLeft size={16} />
                                      </button>
                                    </td>
                                  </tr>
                                ))}
                              </tbody>
                            </table>
                          </div>
                        )}
                      </section>
                    </>
                  ) : (
                    <EmptyState
                      title="اطلاعات شعبه دریافت نشد"
                      description="امکان دریافت جزئیات این شعبه وجود ندارد. دوباره تلاش کنید."
                    />
                  )}
                </section>
              ) : (
                <section className="panel">
                  <div className="panel-header">
                    <div>
                      <h2>فهرست شعب</h2>
                      <p>
                        تعداد شعب: {formatNumber(branches.length)}
                      </p>
                    </div>
                    <Building2 size={21} />
                  </div>

                  {branchesLoading ? (
                    <div className="report-loading">
                      در حال دریافت فهرست شعب...
                    </div>
                  ) : branches.length === 0 ? (
                    <EmptyState
                      title="شعبه‌ای برای نمایش وجود ندارد"
                      description="اطلاعات شعب از کاربران ثبت‌شده در سامانه استخراج می‌شود."
                    />
                  ) : (
                    <div className="table-wrapper">
                      <table className="report-table">
                        <thead>
                          <tr>
                            <th>ردیف</th>
                            <th>نام شعبه</th>
                            <th>تعداد کاربران</th>
                            <th>جزئیات</th>
                          </tr>
                        </thead>

                        <tbody>
                          {branches.map((branch, index) => (
                            <tr key={branch.name}>
                              <td>{formatNumber(index + 1)}</td>
                              <td className="customer-name">
                                {branch.name}
                              </td>
                              <td>{formatNumber(branch.user_count)}</td>
                              <td>
                                <button
                                  className="pagination-button"
                                  onClick={() => {
                                    setSelectedBranchName(branch.name);
                                    setSelectedBranch(null);
                                    setBranchesError("");
                                  }}
                                >
                                  مشاهده اعضا
                                  <ChevronLeft size={16} />
                                </button>
                              </td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  )}
                </section>
              )}
            </div>
          )}

        </main>
      </div>
    </div>
  );
}

export default App;
