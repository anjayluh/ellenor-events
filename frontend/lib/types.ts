export type EventType = "wedding" | "introduction" | "linked";

export type ProjectRole =
  | "OWNER"
  | "PARTNER"
  | "COMMITTEE_CHAIR"
  | "COMMITTEE_MEMBER"
  | "FAMILY_VIEWER"
  | "GUEST_VIEWER";

export type BudgetVisibility = "FULL_ACCESS" | "SUMMARY_ACCESS" | "CONTRIBUTION_ONLY" | "NO_ACCESS";

export type Project = {
  id: string;
  customer_account_id: string;
  type: EventType;
  title: string;
  event_date: string | null;
  partner_user_id?: string | null;
  owner_user_id: string;
  status: string;
  role?: ProjectRole;
  budget_visibility_mode?: BudgetVisibility;
  permissions?: string[];
};

export type MeetingParticipant = {
  id: string;
  meeting_id: string;
  project_id: string;
  user_id: string;
  name?: string | null;
  email?: string | null;
  role?: ProjectRole | string | null;
  attendance_status: "INVITED" | "ACCEPTED" | "DECLINED" | "TENTATIVE";
  responded_at?: string | null;
};

export type MeetingAgendaItem = {
  id: string;
  meeting_id: string;
  project_id: string;
  title: string;
  description?: string | null;
  sort_order: number;
  owner_user_id?: string | null;
  created_at?: string | null;
  updated_at?: string | null;
};

export type MeetingDecision = {
  id: string;
  meeting_id: string;
  project_id: string;
  decision_text: string;
  context?: string | null;
  recorded_by_user_id: string;
  recorder_name?: string | null;
  created_at?: string | null;
  updated_at?: string | null;
};

export type MeetingDocument = {
  id: string;
  meeting_id: string;
  project_id: string;
  document_id: string;
  original_filename?: string | null;
  category?: string | null;
  created_at?: string | null;
};

export type Meeting = {
  id: string;
  project_id: string;
  type: string;
  title: string;
  agenda?: string | null;
  notes?: string | null;
  decisions_log?: string | null;
  status: string;
  scheduled_time: string;
  created_by: string;
  category: string;
  description?: string | null;
  location?: string | null;
  meeting_link?: string | null;
  start_at?: string | null;
  end_at?: string | null;
  timezone?: string | null;
  completed_at?: string | null;
  cancelled_at?: string | null;
  updated_at?: string | null;
  participants: MeetingParticipant[];
  agenda_items: MeetingAgendaItem[];
  decisions: MeetingDecision[];
  follow_up_tasks: Array<{ id: string; title: string; status: string; due_date?: string | null }>;
  documents: MeetingDocument[];
  conflict_ids: string[];
};

export type MeetingSummary = {
  project_id: string;
  total: number;
  planned: number;
  in_progress: number;
  completed: number;
  cancelled: number;
  upcoming: number;
  today: number;
  current_item?: Meeting | null;
  next_item?: Meeting | null;
  conflicts: number;
};

export type AuthUser = {
  id: string;
  name?: string | null;
  phone?: string | null;
  email?: string | null;
  account_type?: "EVENT_OWNER" | "SERVICE_PROVIDER";
  status?: string;
};

export type AuthToken = {
  access_token: string;
  token_type: "bearer";
  refresh_token?: string | null;
  expires_in?: number | null;
  expires_at?: number | null;
  user: AuthUser;
};

export type AuthMessage = {
  status: string;
  message: string;
};

export type BudgetLineItem = {
  id: string;
  project_id: string;
  category: string;
  description: string;
  item_name?: string | null;
  unit_cost: number;
  quantity: number;
  total_cost: number;
  deposited_amount: number;
  balance: number;
  next_deposit_date?: string | null;
  payment_details?: string | null;
  estimated_amount: number;
  actual_amount: number;
  status: string;
};

export type ProjectBudgetItem = {
  function_id?: string | null;
  booking_id?: string | null;
  id: string;
  project_id: string;
  name: string;
  category_id?: string | null;
  category: string;
  description?: string | null;
  vendor_id?: string | null;
  vendor_name?: string | null;
  planned_amount: string | number;
  committed_amount: string | number;
  actual_amount: string | number;
  paid_amount: string | number;
  outstanding_amount: string | number;
  currency: string;
  due_date?: string | null;
  status: string;
  notes?: string | null;
  created_by_user_id?: string | null;
  created_at?: string | null;
  updated_at?: string | null;
  is_overdue: boolean;
  is_upcoming: boolean;
};

export type BudgetCategorySummary = {
  category_id?: string | null;
  category: string;
  planned_amount: string | number;
  committed_amount: string | number;
  actual_amount: string | number;
  paid_amount: string | number;
  outstanding_amount: string | number;
  item_count: number;
};

export type BudgetUpcomingPayment = {
  id: string;
  name: string;
  category: string;
  due_date: string;
  outstanding_amount: string | number;
  currency: string;
};

export type BudgetItemSummary = {
  project_id: string;
  currency: string;
  total_items: number;
  total_planned: string | number;
  total_committed: string | number;
  total_actual: string | number;
  total_paid: string | number;
  total_outstanding: string | number;
  unpaid_items: number;
  overdue_items: number;
  upcoming_payments_count: number;
  paid_items: number;
  partially_paid_items: number;
  utilization_percentage: number;
  paid_percentage: number;
  variance_amount: string | number;
  category_breakdown: BudgetCategorySummary[];
  upcoming_payments: BudgetUpcomingPayment[];
};

export type ProjectBudgetCategory = {
  id: string;
  project_id: string;
  name: string;
  description?: string | null;
  sort_order: number;
  created_at?: string | null;
  updated_at?: string | null;
};

export type ProjectVendorOption = {
  id: string;
  project_id: string;
  name: string;
  category: string;
  status: string;
};

export type TimelineStatus = "UPCOMING" | "IN_PROGRESS" | "COMPLETED" | "CANCELLED";

export type TimelineItem = {
  function_id?: string | null;
  id: string;
  project_id: string;
  title: string;
  description?: string | null;
  category: string;
  start_at: string;
  end_at: string;
  location?: string | null;
  assignee_user_id?: string | null;
  assignee_name?: string | null;
  assignee_email?: string | null;
  created_by_user_id?: string | null;
  status: TimelineStatus;
  stored_status: TimelineStatus;
  notes?: string | null;
  sort_order: number;
  created_at?: string | null;
  updated_at?: string | null;
  duration_minutes: number;
  has_conflict: boolean;
  conflicts: Array<{ id: string; title: string; start_at: string; end_at: string }>;
};

export type TimelineSummaryItem = {
  id: string;
  title: string;
  category: string;
  start_at: string;
  end_at: string;
  location?: string | null;
  assignee_name?: string | null;
  status: TimelineStatus;
};

export type TimelineSummary = {
  project_id: string;
  total: number;
  upcoming: number;
  completed: number;
  cancelled: number;
  today: number;
  in_progress: number;
  conflicts: number;
  current_item?: TimelineSummaryItem | null;
  next_item?: TimelineSummaryItem | null;
  next_upcoming_at?: string | null;
};

export type TimelineAssignee = {
  user_id: string;
  name?: string | null;
  email?: string | null;
  role: ProjectRole;
};

export type CommunicationType = "ANNOUNCEMENT" | "UPDATE" | "REMINDER" | "PLANNING_NOTE";
export type CommunicationPriority = "NORMAL" | "IMPORTANT" | "URGENT";
export type CommunicationAudience = "ALL_MEMBERS" | "SELECTED_MEMBERS";
export type CommunicationRecipientRead = {
  user_id: string;
  user_name?: string | null;
  user_email?: string | null;
  read_at?: string | null;
};

export type Communication = {
  id: string;
  project_id: string;
  author_user_id: string;
  author_name?: string | null;
  author_email?: string | null;
  title: string;
  body: string;
  communication_type: CommunicationType;
  priority: CommunicationPriority;
  audience_mode: CommunicationAudience;
  recipient_user_ids: string[];
  recipient_read_states: CommunicationRecipientRead[];
  recipient_count: number;
  read_recipient_count: number;
  is_pinned: boolean;
  is_archived: boolean;
  published_at?: string | null;
  expires_at?: string | null;
  created_at?: string | null;
  updated_at?: string | null;
  archived_at?: string | null;
  is_read: boolean;
};

export type CommunicationSummary = {
  project_id: string;
  total_active: number;
  unread_count: number;
  pinned_count: number;
  recent: Communication[];
};

export type DocumentCategory = "INVITATION" | "CONTRACT" | "QUOTATION" | "INVOICE" | "RECEIPT" | "VENUE" | "PLANNING" | "FAMILY" | "COMMITTEE" | "OTHER";

export type ProjectDocument = {
  id: string;
  project_id: string;
  uploaded_by_user_id: string;
  original_filename: string;
  mime_type: string;
  file_size_bytes: number;
  category: DocumentCategory;
  description?: string | null;
  is_archived: boolean;
  archived_at?: string | null;
  created_at?: string | null;
  updated_at?: string | null;
};

export type DocumentSummary = {
  project_id: string;
  total: number;
  active: number;
  archived: number;
  total_size_bytes: number;
};

export type ReportGuestSummary = {
  total: number;
  invitations_sent: number;
  invitations_opened: number;
  rsvp_responses: number;
  attending: number;
  not_attending: number;
  pending: number;
  guest_limit?: number | null;
  guest_used: number;
  invitation_email_limit?: number | null;
  invitation_email_used: number;
};

export type ReportMeetingSummary = {
  summary: MeetingSummary;
  decisions: number;
};

export type ReportDocumentSummary = { total: number; active: number; archived: number };

export type ReportCommunicationSummary = {
  total_active: number;
  unread_count: number;
  pinned_count: number;
  recent_titles: string[];
};

export type ReportSummary = {
  project_id: string;
  title: string;
  event_type: string;
  event_date?: string | null;
  generated_at: string;
  guests?: ReportGuestSummary | null;
  budget?: BudgetItemSummary | null;
  vendors?: {
    total: number;
    confirmed: number;
    needs_attention: number;
    outstanding_balance: string | number;
  } | null;
  tasks?: {
    total: number;
    completed: number;
    overdue: number;
    due_today: number;
    completion_percentage: number;
  } | null;
  timeline?: TimelineSummary | null;
  meetings?: ReportMeetingSummary | null;
  documents?: ReportDocumentSummary | null;
  communications?: ReportCommunicationSummary | null;
};

export type Contribution = {
  id: string;
  project_id: string;
  contributor: string;
  pledged: number;
  paid: number;
  status: string;
};

export type BudgetResponse = {
  visibility: BudgetVisibility;
  total?: number | null;
  spent?: number | null;
  remaining?: number | null;
  contribution_progress?: number | null;
  pledged_total?: number | null;
  line_item_total_cost?: number | null;
  line_item_deposited_total?: number | null;
  line_item_balance_total?: number | null;
  line_items?: BudgetLineItem[] | null;
  contributions?: Contribution[] | null;
  items?: ProjectBudgetItem[] | null;
  summary?: BudgetItemSummary | null;
};

export type EventPermission =
  | "event.manage"
  | "budget.edit"
  | "committee.manage"
  | "guest_invites.manage"
  | "vendors.manage"
  | "meetings.manage"
  | "tasks.manage"
  | "documents.manage";

export type CustomerAccount = {
  id: string;
  name: string;
  status: "LEAD" | "ACTIVE" | "SUSPENDED" | "CANCELLED";
  created_at: string;
  updated_at?: string | null;
};

export type CustomerAccountMember = {
  id: string;
  customer_account_id: string;
  user_id: string;
  role: "OWNER" | "MEMBER";
  status: "ACTIVE" | "INACTIVE";
  created_at: string;
};

export type AccountEntitlement = {
  id: string;
  customer_account_id: string;
  key: string;
  quantity?: number | null;
  used_quantity: number;
  status: "ACTIVE" | "INACTIVE" | "EXPIRED" | "CANCELLED";
  starts_at?: string | null;
  expires_at?: string | null;
  metadata: Record<string, unknown>;
  created_at: string;
  updated_at?: string | null;
};

export type CustomerAccountOverview = {
  account: CustomerAccount;
  membership: CustomerAccountMember;
  entitlements: AccountEntitlement[];
  projects: Project[];
};

export type PackagePrice = {
  id: string;
  package_plan_id: string;
  currency: "UGX";
  amount_minor: number;
  billing_interval: "ONE_TIME" | "MONTHLY" | "YEARLY";
  status: "DRAFT" | "ACTIVE" | "INACTIVE" | "ARCHIVED";
  starts_at?: string | null;
  ends_at?: string | null;
  created_at: string;
  updated_at?: string | null;
};

export type PackageEntitlementGrant = {
  id: string;
  package_plan_id: string;
  entitlement_key: string;
  scope: "ACCOUNT" | "EVENT";
  value_type: "BOOLEAN" | "QUANTITY" | "UNLIMITED";
  quantity?: number | null;
  duration_days?: number | null;
  metadata: Record<string, unknown>;
  created_at: string;
  updated_at?: string | null;
};

export type CatalogPackage = {
  id: string;
  code: string;
  name: string;
  description: string;
  status?: "DRAFT" | "ACTIVE" | "INACTIVE" | "ARCHIVED";
  is_public?: boolean;
  is_add_on: boolean;
  display_order: number;
  metadata?: Record<string, unknown>;
  prices: PackagePrice[];
  entitlement_grants: PackageEntitlementGrant[];
  billing_mode: "disabled" | "sandbox" | "live";
  billing_enabled: boolean;
  created_at?: string;
  updated_at?: string | null;
};

export type PaymentTransaction = {
  id: string;
  customer_account_id: string;
  subscription_id?: string | null;
  package_price_id?: string | null;
  amount_minor: number;
  currency: "UGX";
  provider: string;
  provider_reference: string;
  provider_transaction_id?: string | null;
  status: "INITIATED" | "PENDING" | "SUCCESSFUL" | "FAILED" | "CANCELLED" | "REFUNDED";
  created_at: string;
  updated_at?: string | null;
};

export type CustomerSubscription = {
  id: string;
  customer_account_id: string;
  package_plan_id: string;
  package_price_id?: string | null;
  status: "INCOMPLETE" | "ACTIVE" | "PAST_DUE" | "CANCELLED" | "EXPIRED" | "FAILED";
  access_source: "PAID" | "MARKETING";
  currency: "UGX";
  amount_minor: number;
  billing_interval: "ONE_TIME" | "MONTHLY" | "YEARLY";
  current_period_start?: string | null;
  current_period_end?: string | null;
  cancel_at_period_end: boolean;
  cancelled_at?: string | null;
  started_at?: string | null;
  ended_at?: string | null;
  provider: string;
  package_name?: string | null;
  entitlement_summary: Array<Record<string, unknown>>;
  created_at: string;
  updated_at?: string | null;
  lifecycle_status?: string | null;
  next_renewal_at?: string | null;
};

export type BillingOverview = {
  subscriptions: CustomerSubscription[];
  payments: PaymentTransaction[];
  reminders: SubscriptionReminder[];
  billing_mode: "disabled" | "sandbox" | "live";
  billing_enabled: boolean;
  access_mode?: "EARLY_ACCESS" | null;
};

export type SubscriptionReminder = {
  id: string;
  subscription_id: string;
  customer_account_id: string;
  reminder_code: string;
  period_end: string;
  created_at: string;
  acknowledged_at?: string | null;
};

export type CheckoutResponse = {
  transaction_id: string;
  subscription_id: string;
  customer_account_id: string;
  package_price_id: string;
  amount_minor: number;
  currency: "UGX";
  billing_interval: "ONE_TIME" | "MONTHLY" | "YEARLY";
  provider: string;
  provider_reference: string;
  checkout_url: string;
  status: string;
};

export type CheckoutStatus = {
  transaction_id: string;
  subscription_id?: string | null;
  provider: string;
  provider_reference: string;
  payment_status: string;
  subscription_status?: string | null;
  lifecycle_status?: string | null;
  verified: boolean;
  message: string;
};
