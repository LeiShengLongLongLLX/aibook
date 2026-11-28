import { createRouter, createWebHistory } from "vue-router";
import Layout from "./layout/index.vue";

const router = createRouter({
  history: createWebHistory(),
  routes: [
    {
      path: "/login",
      component: () => import("./views/Login.vue"),
      meta: { hidden: true },
    },
    {
      path: "/",
      component: Layout,
      redirect: "/chat",
      children: [
        {
          path: "chat",
          component: () => import("./views/Chat.vue"),
          meta: { title: "对话预约", icon: "ChatDotRound" },
        },
        {
          path: "rooms",
          component: () => import("./views/Rooms.vue"),
          meta: { title: "会议室", icon: "OfficeBuilding" },
        },
        {
          path: "bookings",
          component: () => import("./views/Bookings.vue"),
          meta: { title: "我的预约", icon: "Calendar" },
        },
        {
          path: "account",
          component: () => import("./views/Account.vue"),
          meta: { title: "个人中心", icon: "User" },
        },
        {
          path: "bookings/new",
          component: () => import("./views/BookingForm.vue"),
          meta: { title: "表单预约", icon: "EditPen" },
        },
        {
          path: "admin/rooms",
          component: () => import("./views/AdminRooms.vue"),
          meta: { title: "会议室管理", icon: "Setting", roles: ["admin"] },
        },
        {
          path: "admin/calendar",
          component: () => import("./views/AdminCalendar.vue"),
          meta: { title: "占用日历", icon: "Tickets", roles: ["admin"] },
        },
        {
          path: "admin/users",
          component: () => import("./views/AdminUsers.vue"),
          meta: { title: "用户管理", icon: "UserFilled", roles: ["admin"] },
        },
      ],
    },
    { path: "/:pathMatch(.*)*", redirect: "/chat" },
  ],
});

export default router;
