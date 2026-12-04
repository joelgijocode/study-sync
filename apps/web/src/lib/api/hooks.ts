"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api, unwrap, type Schemas } from "./client";

export type Me = Schemas["MeOut"];
export type Course = Schemas["CourseOut"];
export type Match = Schemas["MatchOut"];
export type Connection = Schemas["ConnectionOut"];
export type Group = Schemas["GroupOut"];
export type GroupDetail = Schemas["GroupDetail"];
export type Suggestion = Schemas["SuggestionOut"];
export type Draft = Schemas["DraftOut"];
export type Dashboard = Schemas["DashboardOut"];
export type ProfileUpdate = Schemas["ProfileUpdate"];
export type Goal = Schemas["EnrollmentIn"]["goal"];

export const keys = {
  me: ["me"] as const,
  courses: ["courses"] as const,
  matches: (courseId?: string | null) => ["matches", courseId ?? "all"] as const,
  match: (id: string) => ["match", id] as const,
  connections: ["connections"] as const,
  groups: (courseId?: string | null, mine?: boolean) => ["groups", courseId ?? "all", !!mine] as const,
  group: (id: string) => ["group", id] as const,
  suggestions: (id: string) => ["suggestions", id] as const,
  dashboard: ["dashboard"] as const,
};

export function useMe(enabled = true) {
  return useQuery({ queryKey: keys.me, queryFn: () => unwrap(api.GET("/api/v1/me")), enabled });
}

export function useCourses() {
  return useQuery({
    queryKey: keys.courses,
    queryFn: () => unwrap(api.GET("/api/v1/courses")),
    staleTime: 60 * 60 * 1000,
  });
}

export function useDashboard() {
  return useQuery({ queryKey: keys.dashboard, queryFn: () => unwrap(api.GET("/api/v1/dashboard")) });
}

export function useMatches(courseId: string | null) {
  return useQuery({
    queryKey: keys.matches(courseId),
    queryFn: () => unwrap(api.GET("/api/v1/matches", { params: { query: { course_id: courseId ?? undefined, limit: 40 } } })),
  });
}

export function useMatch(id: string) {
  return useQuery({
    queryKey: keys.match(id),
    queryFn: () => unwrap(api.GET("/api/v1/matches/{profile_id}", { params: { path: { profile_id: id } } })),
    retry: (count, err) => (err as { status?: number }).status !== 404 && count < 2,
  });
}

export function useConnections() {
  return useQuery({ queryKey: keys.connections, queryFn: () => unwrap(api.GET("/api/v1/connections")) });
}

export function useGroups(courseId: string | null, mine = false) {
  return useQuery({
    queryKey: keys.groups(courseId, mine),
    queryFn: () => unwrap(api.GET("/api/v1/groups", { params: { query: { course_id: courseId ?? undefined, mine } } })),
  });
}

export function useGroup(id: string) {
  return useQuery({
    queryKey: keys.group(id),
    queryFn: () => unwrap(api.GET("/api/v1/groups/{group_id}", { params: { path: { group_id: id } } })),
    retry: (count, err) => (err as { status?: number }).status !== 404 && count < 2,
  });
}

export function useSuggestions(id: string, enabled: boolean) {
  return useQuery({
    queryKey: keys.suggestions(id),
    queryFn: () => unwrap(api.GET("/api/v1/groups/{group_id}/suggestions", { params: { path: { group_id: id } } })),
    enabled,
  });
}

/** Mutations that change the profile return the full MeOut; keep the cache in sync. */
function useMeMutation<TVars>(fn: (vars: TVars) => Promise<Me>) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: fn,
    onSuccess: (me) => {
      qc.setQueryData(keys.me, me);
      qc.invalidateQueries({ queryKey: ["matches"] });
      qc.invalidateQueries({ queryKey: keys.dashboard });
    },
  });
}

export const useUpdateProfile = () =>
  useMeMutation((body: ProfileUpdate) => unwrap(api.PATCH("/api/v1/me/profile", { body })));
export const useSetCourses = () =>
  useMeMutation((body: Schemas["EnrollmentIn"][]) => unwrap(api.PUT("/api/v1/me/courses", { body })));
export const useSetAvailability = () =>
  useMeMutation((body: Schemas["Slot"][]) => unwrap(api.PUT("/api/v1/me/availability", { body })));
export const useSetTopics = () =>
  useMeMutation((body: Schemas["TopicRatingIn"][]) => unwrap(api.PUT("/api/v1/me/topics", { body })));
export const useCompleteOnboarding = () =>
  useMeMutation(() => unwrap(api.POST("/api/v1/me/onboarding/complete")));
export const useConfirmDraft = () =>
  useMeMutation(({ id, ratings }: { id: string; ratings: Schemas["TopicRatingIn"][] }) =>
    unwrap(api.POST("/api/v1/me/learning-profile/drafts/{draft_id}/confirm", {
      params: { path: { draft_id: id } }, body: { ratings },
    })));

export function useCreateDraft() {
  return useMutation({
    mutationFn: (body: Schemas["DraftCreate"]) => unwrap(api.POST("/api/v1/me/learning-profile/drafts", { body })),
  });
}

function useSocialMutation<TVars, TOut>(fn: (vars: TVars) => Promise<TOut>) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: fn,
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: keys.connections });
      qc.invalidateQueries({ queryKey: keys.dashboard });
      qc.invalidateQueries({ queryKey: ["matches"] });
      qc.invalidateQueries({ queryKey: ["match"] });
      qc.invalidateQueries({ queryKey: ["groups"] });
      qc.invalidateQueries({ queryKey: ["group"] });
      qc.invalidateQueries({ queryKey: ["suggestions"] });
    },
  });
}

export const useSendRequest = () =>
  useSocialMutation((body: Schemas["ConnectionCreate"]) => unwrap(api.POST("/api/v1/connections", { body })));
export const useRespondRequest = () =>
  useSocialMutation(({ id, action }: { id: string; action: "accept" | "decline" | "cancel" }) =>
    unwrap(api.PATCH("/api/v1/connections/{connection_id}", { params: { path: { connection_id: id } }, body: { action } })));
export const useBlock = () =>
  useSocialMutation(async (id: string) => {
    await unwrap(api.PUT("/api/v1/blocks/{profile_id}", { params: { path: { profile_id: id } } }));
    return id;
  });
export const useCreateGroup = () =>
  useSocialMutation((body: Schemas["GroupCreate"]) => unwrap(api.POST("/api/v1/groups", { body })));
export const useJoinGroup = () =>
  useSocialMutation((id: string) => unwrap(api.POST("/api/v1/groups/{group_id}/join", { params: { path: { group_id: id } } })));
export const useLeaveGroup = () =>
  useSocialMutation((id: string) => unwrap(api.POST("/api/v1/groups/{group_id}/leave", { params: { path: { group_id: id } } })));

export function useBlocked() {
  return useQuery({ queryKey: ["blocked"], queryFn: () => unwrap(api.GET("/api/v1/blocks")) });
}

export function useUnblock() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id: string) => unwrap(api.DELETE("/api/v1/blocks/{profile_id}", { params: { path: { profile_id: id } } })),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["blocked"] });
      qc.invalidateQueries({ queryKey: ["matches"] });
    },
  });
}

export function useCreateCourse() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (body: Schemas["CourseCreate"]) => unwrap(api.POST("/api/v1/courses", { body })),
    onSuccess: () => qc.invalidateQueries({ queryKey: keys.courses }),
  });
}

export function useAddTopic() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ courseId, name }: { courseId: string; name: string }) =>
      unwrap(api.POST("/api/v1/courses/{course_id}/topics", { params: { path: { course_id: courseId } }, body: { name } })),
    onSuccess: () => qc.invalidateQueries({ queryKey: keys.courses }),
  });
}

// ---- Notifications ----
export type Notification = Schemas["NotificationOut"];

export function useNotifications(enabled = true) {
  return useQuery({
    queryKey: ["notifications"],
    queryFn: () => unwrap(api.GET("/api/v1/notifications")),
    enabled,
    refetchInterval: 60_000,
    refetchOnWindowFocus: true,
  });
}

export function useMarkNotificationsRead() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (ids?: string[]) => unwrap(api.POST("/api/v1/notifications/read", { body: { ids: ids ?? null } })),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["notifications"] }),
  });
}

// ---- Study sessions ----
export type StudySession = Schemas["SessionOut"];

export function useGroupSessions(groupId: string, enabled = true) {
  return useQuery({
    queryKey: ["sessions", "group", groupId],
    queryFn: () => unwrap(api.GET("/api/v1/groups/{group_id}/sessions", { params: { path: { group_id: groupId } } })),
    enabled,
  });
}

export function useUpcomingSessions() {
  return useQuery({
    queryKey: ["sessions", "upcoming"],
    queryFn: () => unwrap(api.GET("/api/v1/sessions/upcoming")),
  });
}

function useSessionMutation<TVars, TOut>(fn: (vars: TVars) => Promise<TOut>) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: fn,
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["sessions"] });
      qc.invalidateQueries({ queryKey: keys.dashboard });
    },
  });
}

export const useCreateSession = () =>
  useSessionMutation(({ groupId, body }: { groupId: string; body: Schemas["SessionCreate"] }) =>
    unwrap(api.POST("/api/v1/groups/{group_id}/sessions", { params: { path: { group_id: groupId } }, body })));
export const useUpdateSession = () =>
  useSessionMutation(({ id, body }: { id: string; body: Schemas["SessionUpdate"] }) =>
    unwrap(api.PATCH("/api/v1/sessions/{session_id}", { params: { path: { session_id: id } }, body })));
export const useRsvp = () =>
  useSessionMutation(({ id, status }: { id: string; status: Schemas["RsvpIn"]["status"] }) =>
    unwrap(api.PUT("/api/v1/sessions/{session_id}/rsvp", { params: { path: { session_id: id } }, body: { status } })));
export const useCheckIn = () =>
  useSessionMutation((id: string) =>
    unwrap(api.POST("/api/v1/sessions/{session_id}/check-in", { params: { path: { session_id: id } } })));
export const useSessionFeedback = () =>
  useSessionMutation(({ id, items }: { id: string; items: Schemas["FeedbackIn"][] }) =>
    unwrap(api.POST("/api/v1/sessions/{session_id}/feedback", { params: { path: { session_id: id } }, body: { items } })));

// ---- Account ----
export function useDeleteAccount() {
  return useMutation({ mutationFn: () => unwrap(api.DELETE("/api/v1/me")) });
}

// ---- Group workspace: tasks and notes ----
export type Task = Schemas["TaskOut"];
export type Note = Schemas["NoteOut"];

function useWorkspaceMutation<TVars, TOut>(fn: (vars: TVars) => Promise<TOut>) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: fn,
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["tasks"] });
      qc.invalidateQueries({ queryKey: ["notes"] });
      qc.invalidateQueries({ queryKey: ["deadlines"] });
      qc.invalidateQueries({ queryKey: ["analytics"] });
    },
  });
}

export function useTasks(groupId: string) {
  return useQuery({
    queryKey: ["tasks", groupId],
    queryFn: () => unwrap(api.GET("/api/v1/groups/{group_id}/tasks", { params: { path: { group_id: groupId } } })),
  });
}
export const useCreateTask = () =>
  useWorkspaceMutation(({ groupId, body }: { groupId: string; body: Schemas["TaskCreate"] }) =>
    unwrap(api.POST("/api/v1/groups/{group_id}/tasks", { params: { path: { group_id: groupId } }, body })));
export const useUpdateTask = () =>
  useWorkspaceMutation(({ id, body }: { id: string; body: Schemas["TaskUpdate"] }) =>
    unwrap(api.PATCH("/api/v1/tasks/{task_id}", { params: { path: { task_id: id } }, body })));
export const useDeleteTask = () =>
  useWorkspaceMutation((id: string) => unwrap(api.DELETE("/api/v1/tasks/{task_id}", { params: { path: { task_id: id } } })));

export function useDeadlines() {
  return useQuery({ queryKey: ["deadlines"], queryFn: () => unwrap(api.GET("/api/v1/me/deadlines")) });
}

export function useNotes(groupId: string) {
  return useQuery({
    queryKey: ["notes", groupId],
    queryFn: () => unwrap(api.GET("/api/v1/groups/{group_id}/notes", { params: { path: { group_id: groupId } } })),
  });
}
export const useCreateNote = () =>
  useWorkspaceMutation(({ groupId, body }: { groupId: string; body: Schemas["NoteCreate"] }) =>
    unwrap(api.POST("/api/v1/groups/{group_id}/notes", { params: { path: { group_id: groupId } }, body })));
export const useUpdateNote = () =>
  useWorkspaceMutation(({ id, body }: { id: string; body: Schemas["NoteUpdate"] }) =>
    unwrap(api.PATCH("/api/v1/notes/{note_id}", { params: { path: { note_id: id } }, body })));
export const useDeleteNote = () =>
  useWorkspaceMutation((id: string) => unwrap(api.DELETE("/api/v1/notes/{note_id}", { params: { path: { note_id: id } } })));

// ---- Analytics and auto-grouping ----
export type Analytics = Schemas["AnalyticsOut"];
export type AutoGroup = Schemas["AutoGroupOut"];

export function useAnalytics() {
  return useQuery({ queryKey: ["analytics"], queryFn: () => unwrap(api.GET("/api/v1/me/analytics")) });
}

export function useAutoGroup(courseId: string | null) {
  return useQuery({
    queryKey: ["auto-group", courseId],
    queryFn: () => unwrap(api.GET("/api/v1/courses/{course_id}/auto-group", { params: { path: { course_id: courseId! } } })),
    enabled: !!courseId,
    staleTime: 0,
  });
}

export function useCreateAutoGroup() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ courseId, body }: { courseId: string; body: Schemas["AutoGroupCreate"] }) =>
      unwrap(api.POST("/api/v1/courses/{course_id}/auto-group", { params: { path: { course_id: courseId } }, body })),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["groups"] });
      qc.invalidateQueries({ queryKey: ["auto-group"] });
      qc.invalidateQueries({ queryKey: keys.dashboard });
    },
  });
}
