
const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000";

export interface User {
  id: number;
  username: string;
  full_name: string;
  role: string;
  branch: string;
}

export interface UserListResponse {
  total: number;
  items: UserDetail[];
}

export interface UserDetail extends User {
  is_active: boolean;
  created_at: string | null;
}

export interface Branch {
  name: string;
  user_count: number;
}

export interface BranchListResponse {
  total: number;
  items: Branch[];
}

export interface BranchDetail {
  name: string;
  user_count: number;
  users: UserDetail[];
}


export interface LoginResponse {
  access_token: string;
  token_type: string;
  user: User;
}

export interface NetSalesResponse {
  start_date: string;
  end_date: string;
  service_id: number | null;
  net_sales_rial: number;
}

export interface ActiveCustomersResponse {
  report_date: string;
  active_customer_count: number;
}

export interface TopService {
  service_id: number;
  service_name: string;
  net_sales_rial: number;
}

export interface TopServicesResponse {
  items: TopService[];
}

export interface OverdueCustomer {
  customer_id: number;
  customer_name: string;
  overdue_balance_rial: number;
}

export interface OverdueBalancesResponse {
  report_date: string;
  items: OverdueCustomer[];
}

export interface MonthlyComparisonResponse {
  first_month: string;
  first_sales_rial: number;
  second_month: string;
  second_sales_rial: number;
  difference_rial: number;
  percentage_change: number | null;
  explanation: string | null;
}

export interface AssistantChatRequest {
  message: string;
  conversation_id?: string | null;
}

export interface AssistantChatResponse {
  conversation_id: string;
  answer: string;
  executed_tools: string[];
  model: string | null;
  usage: {
    prompt_tokens?: number;
    completion_tokens?: number;
    [key: string]: unknown;
  };
  message_id: number;
}

export interface Conversation {
  id: string;
  title: string | null;
  created_at: string;
  updated_at: string;
}
export interface ConversationListResponse {
  total: number;
  items: Conversation[];
}
export interface ConversationMessage {
  id: number;
  role: string;
  content: string | null;
  tool_name: string | null;
  tool_call_id: string | null;
  tool_calls: unknown[] | null;
  tool_result: unknown;
  model: string | null;
  created_at: string;
}

export interface ConversationHistoryResponse {
  conversation: Conversation;
  messages: ConversationMessage[];
}

function getToken(): string | null {
  return localStorage.getItem("access_token");
}

async function request<T>(
  path: string,
  options: RequestInit = {},
): Promise<T> {
  const token = getToken();
  const headers = new Headers(options.headers);

  if (options.body && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }

  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }

  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...options,
    headers,
  });

  if (!response.ok) {
    const errorBody = await response.json().catch(() => null);
    const message =
      errorBody?.detail || `خطای سرور (${response.status})`;
    throw new Error(message);
  }

  if (response.status === 204) {
    return undefined as T;
  }

  return response.json() as Promise<T>;
}

export async function login(
  username: string,
  password: string,
): Promise<LoginResponse> {
  const body = new URLSearchParams();
  body.set("username", username);
  body.set("password", password);

  const response = await fetch(`${API_BASE_URL}/auth/login`, {
    method: "POST",
    headers: {
      "Content-Type": "application/x-www-form-urlencoded",
    },
    body,
  });

  if (!response.ok) {
    const errorBody = await response.json().catch(() => null);
    throw new Error(
      errorBody?.detail || "نام کاربری یا رمز عبور اشتباه است.",
    );
  }

  const data = (await response.json()) as LoginResponse;
  localStorage.setItem("access_token", data.access_token);
  return data;
}

export async function getCurrentUser(): Promise<User> {
  return request<User>("/auth/me");
}
export async function getUsers(): Promise<UserListResponse> {
  return request<UserListResponse>("/users");
}

export async function getUserDetail(
  userId: number,
): Promise<UserDetail> {
  return request<UserDetail>(`/users/${userId}`);
}

export async function getBranches(): Promise<BranchListResponse> {
  return request<BranchListResponse>("/branches");
}

export async function getBranchDetail(
  branchName: string,
): Promise<BranchDetail> {
  return request<BranchDetail>(
    `/branches/${encodeURIComponent(branchName)}`,
  );
}
export function logout(): void {
  localStorage.removeItem("access_token");
}

export async function getNetSales(
  startDate: string,
  endDate: string,
): Promise<NetSalesResponse> {
  const params = new URLSearchParams({
    start_date: startDate,
    end_date: endDate,
  });

  return request<NetSalesResponse>(
    `/analytics/net-sales?${params.toString()}`,
  );
}

export async function getActiveCustomers(
  reportDate: string,
): Promise<ActiveCustomersResponse> {
  const params = new URLSearchParams({
    report_date: reportDate,
  });

  return request<ActiveCustomersResponse>(
    `/analytics/active-customers?${params.toString()}`,
  );
}

export async function getTopServices(
  startDate: string,
  endDate: string,
): Promise<TopServicesResponse> {
  const params = new URLSearchParams({
    start_date: startDate,
    end_date: endDate,
  });

  return request<TopServicesResponse>(
    `/analytics/top-services?${params.toString()}`,
  );
}

export async function getOverdueBalances(
  reportDate: string,
): Promise<OverdueBalancesResponse> {
  const params = new URLSearchParams({
    report_date: reportDate,
  });

  return request<OverdueBalancesResponse>(
    `/analytics/overdue-balances?${params.toString()}`,
  );
}

export async function getMonthlyComparison(
  firstMonth: string,
  secondMonth: string,
): Promise<MonthlyComparisonResponse> {
  const params = new URLSearchParams({
    first_month: firstMonth,
    second_month: secondMonth,
  });

  return request<MonthlyComparisonResponse>(
    `/analytics/compare-months?${params.toString()}`,
  );
}

export async function sendAssistantMessage(
  message: string,
  conversationId?: string | null,
): Promise<AssistantChatResponse> {
  const body: AssistantChatRequest = {
    message,
    conversation_id: conversationId || null,
  };

  return request<AssistantChatResponse>("/assistant/chat", {
    method: "POST",
    body: JSON.stringify(body),
  });
}

export async function getConversationHistory(
  conversationId: string,
): Promise<ConversationHistoryResponse> {
  return request<ConversationHistoryResponse>(
    `/assistant/conversations/${encodeURIComponent(conversationId)}`,
  );
}
export async function getConversations(): Promise<ConversationListResponse> {
  return request<ConversationListResponse>("/assistant/conversations", {
    method: "GET",
  });
}
