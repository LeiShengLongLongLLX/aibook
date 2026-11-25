import { createRouter, createWebHistory } from "vue-router";
import { getToken, getUserCache } from "./api";
import Login from "./views/Login.vue";
import Chat from "./views/Chat.vue";
import Rooms from "./views/Rooms.vue";
import Bookings from "./views/Bookings.vue";
import BookingForm from "./views/BookingForm.vue";
import AdminRooms from "./views/AdminRooms.vue";
import AdminCalendar from "./views/AdminCalendar.vue";
import Account from "./views/Account.vue";

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: "/login", component: Login, meta: { public: true } },
    { path: "/", redirect: "/login" },
    { path: "/chat", component: Chat },
    { path: "/rooms", component: Rooms },
    { path: "/bookings", component: Bookings },
    { path: "/bookings/new", component: BookingForm },
    { path: "/account", component: Account },
    { path: "/admin/rooms", component: AdminRooms, meta: { admin: true } },
    { path: "/admin/calendar", component: AdminCalendar, meta: { admin: true } },
  ],
});

router.beforeEach((to) => {
  const token = getToken();
  if (!to.meta.public && !token) return "/login";
  if (to.path === "/login" && token) return "/chat";
  if (to.meta.admin) {
    const user = getUserCache();
    if (!user || user.role !== "admin") return "/chat";
  }
  return true;
});

export default router;
