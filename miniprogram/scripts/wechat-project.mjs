import { readFile, writeFile } from "node:fs/promises";
import { loadEnv } from "vite";

const folder = new URL("../dist/build/mp-weixin/", import.meta.url);
const path = new URL("project.config.json", folder);
const config = JSON.parse(await readFile(path, "utf8").catch(() => "{}"));
const env = loadEnv("production", process.cwd(), "");
const appid = (process.env.AIBOOK_WECHAT_APPID ?? env.AIBOOK_WECHAT_APPID ?? "").trim();
const project = {
  ...config,
  appid: appid || "touristappid",
  projectname: "AIBook",
  compileType: "miniprogram",
  miniprogramRoot: "./",
  setting: { ...config.setting, urlCheck: Boolean(appid) },
};
await writeFile(path, JSON.stringify(project, null, 2) + "\n");
