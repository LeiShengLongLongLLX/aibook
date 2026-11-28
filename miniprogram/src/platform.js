import { reactive } from "vue";

const route = reactive({ path: "/login", query: {}, revision: 0 });
const router = {
  push(path, query = {}) {
    route.path = path;
    route.query = query;
    route.revision += 1;
    uni.pageScrollTo({ scrollTop: 0, duration: 0 });
  },
};

export const useRoute = () => route;
export const useRouter = () => router;

export function confirmAction(content, title = "确认操作") {
  return new Promise((resolve) => {
    uni.showModal({ title, content, confirmText: "确认", success: (result) => resolve(result.confirm), fail: () => resolve(false) });
  });
}

export function chooseImage() {
  return new Promise((resolve, reject) => {
    uni.chooseImage({
      count: 1,
      sizeType: ["compressed", "original"],
      success: ({ tempFilePaths }) => resolve(tempFilePaths[0] || ""),
      fail: (error) => finishPicker(error, resolve, reject),
    });
  });
}

function finishPicker(error, resolve, reject) {
  if (error.errMsg?.includes("cancel")) resolve(null);
  else reject(new Error(error.errMsg || "无法打开文件选择器"));
}

export function chooseDocument() {
  return new Promise((resolve, reject) => {
    wx.chooseMessageFile({
      count: 1,
      type: "file",
      extension: ["pdf", "doc", "docx", "txt", "xlsx"],
      success: ({ tempFiles }) => resolve(tempFiles[0] || null),
      fail: (error) => finishPicker(error, resolve, reject),
    });
  });
}

export async function uploadNamedDocument(file, upload) {
  const name = file.name.replace(/[\\/\u0000-\u001f]/g, "_");
  if (!/\.(pdf|doc|docx|txt|xlsx)$/i.test(name)) throw new Error("只支持 PDF、Word、TXT 或 Excel");
  const fs = wx.getFileSystemManager();
  const dir = `${wx.env.USER_DATA_PATH}/aibook-${Date.now()}-${Math.random().toString(36).slice(2)}`;
  const path = `${dir}/${name}`;
  fs.mkdirSync(dir);
  try {
    fs.copyFileSync(file.path, path);
    return await upload(path);
  } finally {
    fs.rmdir({ dirPath: dir, recursive: true });
  }
}

const CHINA_OFFSET = 8 * 60 * 60 * 1000;

export function chinaDateTime(value = new Date()) {
  return new Date(new Date(value).getTime() + CHINA_OFFSET).toISOString();
}

export function displayDateTime(value) {
  const date = new Date(value);
  if (!Number.isFinite(date.getTime())) return "";
  return chinaDateTime(date).slice(0, 19).replace("T", " ");
}

export function formatRange(start, end) {
  if (!start || !end) return "";
  const first = displayDateTime(start);
  const last = displayDateTime(end);
  if (!first || !last) return `${start} ~ ${end}`;

  const short = (value) => `${Number(value.slice(5, 7))}月${Number(value.slice(8, 10))}日 ${value.slice(11, 16)}`;
  const sameDay = first.slice(0, 10) === last.slice(0, 10);
  return `${short(first)} ~ ${sameDay ? last.slice(11, 16) : short(last)}`;
}
