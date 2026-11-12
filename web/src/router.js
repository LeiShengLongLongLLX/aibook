import { createRouter, createWebHistory } from "vue-router";
import { getToken } from "./api";
import Login from "./views/Login.vue";
import Chat from "./views/Chat.vue";
import Rooms from "./views/Rooms.vue";
import Bookings from "./views/Bookings.vue";
import BookingForm from "./views/BookingForm.vue";
import AdminRooms from "./views/AdminRooms.vue";
import AdminCalendar from "./views/AdminCalendar.vue";

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: "/login", component: Login },
    { path: "/", redirect: "/chat" },
    { path: "/chat", component: Chat },
    { path: "/rooms", component: Rooms },
    { path: "/bookings", component: Bookings },
    { path: "/bookings/new", component: BookingForm },
    { path: "/admin/rooms", component: AdminRooms },
    { path: "/admin/calendar", component: AdminCalendar },
  ],
});

router.beforeEach((to) => {
  if (to.path !== "/login" && !getToken()) return "/login";
  if (to.path === "/login" && getToken()) return "/chat";
  return true;
});

export default router;
