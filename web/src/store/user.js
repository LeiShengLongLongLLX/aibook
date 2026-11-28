import { defineStore } from "pinia";
import { api, clearToken, getToken, getUserCache, setToken, setUserCache } from "../api";

export const useUserStore = defineStore("user", {
  state: () => ({
    token: getToken(),
    info: getUserCache(),
  }),
  getters: {
    role: (s) => s.info?.role || "",
    name: (s) => s.info?.name || "",
    employeeNo: (s) => s.info?.employee_no || "",
    avatarUrl: (s) => s.info?.avatar_url || "",
  },
  actions: {
    async login(employee_no, password) {
      const data = await api.login(employee_no, password);
      this.token = data.access_token;
      setToken(data.access_token);
    },
    async loadUser() {
      this.info = await api.me();
      setUserCache(this.info);
      return this.info;
    },
    setInfo(info) {
      this.info = info;
      setUserCache(info);
    },
    async logout() {
      this.token = "";
      this.info = null;
      clearToken();
    },
  },
});
