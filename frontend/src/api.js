import { getInitData } from "./telegram.js";
import { trackGoal } from "./analytics.js";

export class ApiError extends Error {
  constructor(body, status) {
    super(body?.message || "Ошибка запроса");
    this.body = body;
    this.status = status;
  }
}

const initData = () => getInitData() || import.meta.env.VITE_DEV_INIT_DATA || "";

async function request(method, path, json) {
  const headers = { Authorization: `tma ${initData()}` };
  if (json !== undefined) headers["Content-Type"] = "application/json";
  let res;
  try {
    res = await fetch(path, { method, headers, body: json === undefined ? undefined : JSON.stringify(json) });
  } catch {
    throw new ApiError({ code: "SYS_DB_UNAVAILABLE" }, 0);
  }
  let data = null;
  try {
    data = await res.json();
  } catch {
    // Empty or non-JSON response.
  }
  if (!res.ok) throw new ApiError(data?.code ? data : { code: "SYS_INTERNAL" }, res.status);
  trackSuccessfulMutation(method, path, json);
  return data;
}

function trackSuccessfulMutation(method, path, body) {
  const route = path.split("?")[0];

  if (method === "POST" && route === "/auth/telegram") trackGoal("session_started");
  if (method === "PUT" && route === "/me/profile") trackGoal("profile_saved");
  if (method === "POST" && route === "/projects") trackGoal("project_created");
  if (method === "POST" && /^\/projects\/\d+\/publish$/.test(route)) trackGoal("project_published");
  if (method === "POST" && /^\/roles\/\d+\/applications$/.test(route)) trackGoal("application_sent");
  if (method === "PATCH" && /^\/applications\/\d+$/.test(route) && body?.status === "accepted") {
    trackGoal("application_accepted");
    trackGoal("team_member_joined");
  }
  if (method === "POST" && /^\/projects\/\d+\/tasks$/.test(route)) trackGoal("project_task_created");
}

function queryString(params = {}) {
  const search = new URLSearchParams();
  Object.entries(params).forEach(([key, value]) => {
    if (value !== undefined && value !== null && String(value).trim() !== "") search.set(key, String(value));
  });
  const result = search.toString();
  return result ? `?${result}` : "";
}

export const api = {
  login: () => request("POST", "/auth/telegram"),
  me: () => request("GET", "/me"),
  addRole: (role) => request("POST", "/me/roles", { role }),
  directions: () => request("GET", "/directions"),
  searchSkills: (query) => request("GET", `/skills?query=${encodeURIComponent(query)}`),
  getProfile: () => request("GET", "/me/profile"),
  saveProfile: (profile) => request("PUT", "/me/profile", profile),
  getMyPortfolioItems: () => request("GET", "/me/portfolio"),
  addPortfolioItem: (item) => request("POST", "/me/portfolio", item),
  deletePortfolioItem: (itemId) => request("DELETE", `/me/portfolio/${itemId}`),
  getMyProjects: () => request("GET", "/me/projects"),
  getProject: (id) => request("GET", `/projects/${id}`),
  deleteProject: (id) => request("DELETE", `/projects/${id}`),
  createProject: (project) => request("POST", "/projects", project),
  updateProject: (id, project) => request("PATCH", `/projects/${id}`, project),
  publishProject: (id) => request("POST", `/projects/${id}/publish`),
  confirmProject: (id) => request("POST", `/projects/${id}/confirm`),
  getCatalogProjects: (filters) => request("GET", `/catalog/projects${queryString(filters)}`),
  getMyFavorites: () => request("GET", "/me/favorites"),
  addFavorite: (target_type, target_id) => request("POST", "/me/favorites", { target_type, target_id }),
  removeFavorite: (target_type, target_id) => request("DELETE", `/me/favorites/${target_type}/${target_id}`),
  getCatalogSpecialists: (filters) => request("GET", `/catalog/specialists${queryString(filters)}`),
  getSpecialist: (profileId) => request("GET", `/catalog/specialists/${profileId}`),
  getRecommendedProjects: () => request("GET", "/me/recommendations/projects"),
  getRecommendedSpecialists: () => request("GET", "/me/recommendations/specialists"),
  getDashboard: (role) => request("GET", `/me/dashboard?role=${encodeURIComponent(role)}`),
  getFounderInbox: () => request("GET", "/me/applications/inbox?limit=50"),
  getMyTeams: () => request("GET", "/me/team"),
  leaveTeam: (memberId) => request("DELETE", `/me/team/${memberId}`),
  removeProjectMember: (projectId, memberId) => request("DELETE", `/projects/${projectId}/team/${memberId}`),
  getProjectTeam: (projectId) => request("GET", `/projects/${projectId}/team`),
  getProjectTasks: (projectId) => request("GET", `/projects/${projectId}/tasks`),
  createProjectTask: (projectId, task) => request("POST", `/projects/${projectId}/tasks`, task),
  updateProjectTask: (projectId, taskId, patch) => request("PATCH", `/projects/${projectId}/tasks/${taskId}`, patch),
  deleteProjectTask: (projectId, taskId) => request("DELETE", `/projects/${projectId}/tasks/${taskId}`),
  updateProjectRoleStatus: (projectId, roleId, status) => request("PATCH", `/projects/${projectId}/roles/${roleId}/status`, { status }),
  updateProjectRecruitment: (projectId, status) => request("PATCH", `/projects/${projectId}/recruitment`, { status }),
  applyToRole: (roleId, application) => request("POST", `/roles/${roleId}/applications`, application),
  getMyApplications: () => request("GET", "/me/applications"),
  getProjectApplications: (projectId) => request("GET", `/projects/${projectId}/applications`),
  updateApplication: (applicationId, decision) => request("PATCH", `/applications/${applicationId}`, decision),
  getProjectMessages: (projectId, params = {}) => request("GET", `/projects/${projectId}/messages${queryString(params)}`),
  sendProjectMessage: (projectId, body) => request("POST", `/projects/${projectId}/messages`, { body }),
  getNotifications: (params = {}) => request("GET", `/me/notifications${queryString(params)}`),
  markNotificationRead: (notificationId) => request("PATCH", `/me/notifications/${notificationId}/read`),
  markAllNotificationsRead: () => request("POST", "/me/notifications/read-all"),
};
