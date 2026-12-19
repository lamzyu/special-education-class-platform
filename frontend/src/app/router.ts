import { createRouter, createWebHistory } from "vue-router";
import { currentUser, loadUser } from "./session";

export const router = createRouter({
  history: createWebHistory(),
  routes: [
{
      path: "/lessons/:id/print",
      component: () => import("../features/print/PrintPage.vue"),
    },
    {
      path: "/reports/:report_id/print",
      component: () => import("../features/print/PrintPage.vue"),
    },
    { path: "/", component: () => import("../features/home/HomePage.vue") },
    {
      path: "/articles/:slug",
      name: "home-article",
      component: () => import("../features/home/ArticlePage.vue"),
    },
    {
      path: "/login",
      component: () => import("../features/auth/LoginPage.vue"),
    },
    {
      path: "/students",
      component: () => import("../features/students/StudentsPage.vue"),
    },
    {
      path: "/students/:id/abc/:recordId",
      component: () => import("../features/students/StudentProfilePage.vue"),
    },
    {
      path: "/students/:id/growth/:growthId",
      component: () => import("../features/students/StudentProfilePage.vue"),
    },
    {
      path: "/students/:id",
      component: () => import("../features/students/StudentProfilePage.vue"),
    },
    { path: "/student-materials", component: () => import("../features/student-materials/StudentMaterialsPage.vue") },
    { path: "/student-materials/:material_id", component: () => import("../features/student-materials/StudentMaterialsPage.vue") },
    { path: "/lessons/:id/student-materials", component: () => import("../features/student-materials/GenerateMaterialsPage.vue") },
    {
      path: "/lessons",
      component: () => import("../features/lessons/LessonsPage.vue"),
    },
    {
      path: "/lessons/:id/prepare",
      component: () => import("../features/preparation/PreparePage.vue"),
    },
    {
      path: "/classroom",
      component: () => import("../features/classroom/ClassroomLibraryPage.vue"),
    },
    {
      path: "/reports",
      component: () => import("../features/reports/ReportsPage.vue"),
    },
    {
      path: "/lessons/:id/classroom",
      component: () => import("../features/classroom/ClassroomPage.vue"),
      meta: { standalone: true },
    },
    {
      path: "/lessons/:id/review",
      component: () => import("../features/classroom/LessonReviewPage.vue"),
    },
    {
      path: "/lessons/:id/report",
      component: () => import("../features/reports/ReportWorkspacePage.vue"),
    },
    {
      path: "/aac",
      component: () => import("../features/aac/AacPage.vue"),
      meta: { title: "AAC 沟通工具", public: true },
    },
    {
      path: "/knowledge-graph",
      component: () =>
        import("../features/knowledge-graph/KnowledgeGraphPage.vue"),
      meta: { title: "教师学习图谱", public: true },
    },
    {
        path: "/display/:token",
        component: () => import("../features/display/DisplayPage.vue"),
        meta: { standalone: true, public: true },
    },
  ],
});
router.beforeEach(async (to) => {
  if (to.path === "/login" || to.meta.public) return;
  if (!currentUser.value && !(await loadUser())) return "/login";
});
