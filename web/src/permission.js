import router from "./router";
import { getToken } from "./api";
import { useUserStore } from "./store/user";

router.beforeEach(async (to) => {
  const userStore = useUserStore();

  if (to.path === "/login") {
    return getToken() ? "/chat" : true;
  }
  if (!getToken()) {
    return `/login?redirect=${encodeURIComponent(to.fullPath)}`;
  }
  if (!userStore.info) {
    try {
      await userStore.loadUser();
    } catch {
      await userStore.logout();
      return "/login";
    }
  }
  if (to.meta.roles && !to.meta.roles.includes(userStore.role)) {
    return "/chat";
  }
  return true;
});
