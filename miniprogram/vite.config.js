import { defineConfig, loadEnv } from "vite";
import uni from "@dcloudio/vite-plugin-uni";

export default defineConfig(({ mode }) => {
  const config = loadEnv(mode, process.cwd(), "");
  const appid = (process.env.AIBOOK_WECHAT_APPID ?? config.AIBOOK_WECHAT_APPID ?? "").trim();
  const base = (process.env.VITE_AIBOOK_API_BASE ?? config.VITE_AIBOOK_API_BASE ?? "http://10.4.22.230").trim().replace(/\/+$/, "");
  const url = new URL(base);
  if (!/^https?:$/.test(url.protocol) || url.origin !== base) {
    throw new Error("接口地址应为 HTTP 或 HTTPS 服务地址，不附带路径。");
  }
  if (appid && (!/^wx[0-9a-f]{16}$/i.test(appid) || url.protocol !== "https:"
    || !/[a-z][a-z0-9.-]*\.[a-z]/i.test(url.hostname))) {
    throw new Error("正式小程序需要有效的 AppID 和 HTTPS 接口域名。");
  }
  return {
    plugins: [uni()],
    define: { __AIBOOK_API_BASE__: JSON.stringify(base) },
  };
});
