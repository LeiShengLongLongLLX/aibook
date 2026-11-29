<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref } from "vue";
import { useRouter } from "vue-router";
import { ElMessage, ElMessageBox } from "element-plus";
import { api, chatStream } from "../api";
import { useUserStore } from "../store/user";

const router = useRouter();
const userStore = useUserStore();
const avatarSrc = computed(() => userStore.info?.avatar_url || "/default-avatar.svg");
const input = ref("");
const listening = ref(false);
let recognition = null;
let voicePrefix = "";
const messages = ref([]);
const sessions = ref([]);
const activeId = ref(null);
const loading = ref(false);
const ready = ref(false);
const historyError = ref("");
const logEl = ref(null);
const keyword = ref("");
const sidebarOpen = ref(true);

const visibleSessions = computed(() => {
  const query = keyword.value.trim().toLowerCase();
  if (!query) return sessions.value;
  return sessions.value.filter((item) => (item.title || "").toLowerCase().includes(query));
});

const drafts = {};
const provider = ref("deepseek");
const models = [
  { id: "deepseek", label: "DeepSeek" },
  { id: "qwen", label: "Qwen" },
  { id: "kimi", label: "Kimi" },
];
const currentModel = computed(() => models.find((item) => item.id === provider.value) || models[0]);

function chooseModel(id) {
  provider.value = id;
}

function normalizeMessage(item) {
  return {
    id: item.id,
    role: item.role,
    text: item.text || "",
    cards: Array.isArray(item.cards) ? item.cards : [],
  };
}

function formatTime(value) {
  if (!value) return "";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "";
  const hour = String(date.getHours()).padStart(2, "0");
  const minute = String(date.getMinutes()).padStart(2, "0");
  return `${date.getMonth() + 1}月${date.getDate()}日 ${hour}:${minute}`;
}

async function scrollLog() {
  await nextTick();
  if (logEl.value) logEl.value.scrollTop = logEl.value.scrollHeight;
}

function stashDraft() {
  if (activeId.value != null) drafts[activeId.value] = input.value;
}

function restoreDraft(id) {
  input.value = drafts[id] || "";
}

function showSession(detail) {
  activeId.value = detail.id;
  messages.value = (detail.messages || []).map(normalizeMessage);
}

async function loadSessions() {
  historyError.value = "";
  try {
    sessions.value = await api.chatSessions();
    if (!sessions.value.length) {
      await createChat();
      return;
    }
    await openSession(sessions.value[0].id, true);
  } catch (e) {
    historyError.value = e.message || "无法加载聊天记录";
  } finally {
    ready.value = true;
    await scrollLog();
  }
}

async function openSession(id, force = false) {
  if (loading.value || (!force && id === activeId.value)) return;
  stashDraft();
  historyError.value = "";
  try {
    const detail = await api.chatSession(id);
    showSession(detail);
    restoreDraft(id);
    await scrollLog();
  } catch (e) {
    historyError.value = e.message || "无法打开这条聊天";
  }
}

async function createChat() {
  if (loading.value) return;
  const current = sessions.value.find((item) => item.id === activeId.value);
  const untouched =
    current && current.title === "新对话" && !messages.value.some((item) => item.role === "user");
  if (untouched && !input.value.trim()) return;
  stashDraft();
  historyError.value = "";
  try {
    const created = await api.createChatSession();
    sessions.value = [created, ...sessions.value.filter((item) => item.id !== created.id)];
    showSession(created);
    restoreDraft(created.id);
    await scrollLog();
  } catch (e) {
    historyError.value = e.message || "无法新建对话";
  }
}

async function removeSession(item) {
  if (loading.value) return;
  try {
    await ElMessageBox.confirm("删除这条聊天记录？", "提示", { type: "warning" });
  } catch {
    return;
  }
  historyError.value = "";
  try {
    await api.deleteChatSession(item.id);
    delete drafts[item.id];
    sessions.value = sessions.value.filter((session) => session.id !== item.id);
    if (activeId.value !== item.id) return;
    if (sessions.value.length) {
      await openSession(sessions.value[0].id, true);
      return;
    }
    activeId.value = null;
    messages.value = [];
    await createChat();
  } catch (e) {
    historyError.value = e.message || "删除失败";
  }
}

async function syncActive() {
  if (!activeId.value) return;
  const currentId = activeId.value;
  try {
    const [detail, list] = await Promise.all([api.chatSession(currentId), api.chatSessions()]);
    sessions.value = list;
    if (activeId.value === currentId) showSession(detail);
  } catch {
    // 发送过程中的本地内容先保留，下次进入仍会从账号记录里读取。
  }
}

function goConfirm(item) {
  const q = new URLSearchParams({
    room_id: item.room_id,
    start_at: item.start_at,
    end_at: item.end_at,
    people: String(item.people || ""),
    source: "chat",
  });
  router.push(`/bookings/new?${q.toString()}`);
}

function goForm(slots = {}) {
  const q = new URLSearchParams();
  if (slots.date && slots.start_time) q.set("date", slots.date);
  if (slots.start_time) q.set("start_time", slots.start_time);
  if (slots.duration_min) q.set("duration_min", String(slots.duration_min));
  if (slots.people) q.set("people", String(slots.people));
  if (slots.need_projector) q.set("need_projector", "1");
  router.push(`/bookings/new?${q.toString()}`);
}

function stopVoice() {
  recognition?.stop();
}

function toggleVoice() {
  if (loading.value) return;
  if (listening.value) {
    stopVoice();
    return;
  }
  const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SpeechRecognition || !window.isSecureContext) {
    ElMessage.warning(
      window.isSecureContext
        ? "当前浏览器不支持语音输入，请使用 Chrome 或 Edge"
        : "麦克风只能在 HTTPS 或 localhost 下使用，当前 HTTP 地址无法打开"
    );
    return;
  }
  const engine = new SpeechRecognition();
  recognition = engine;
  engine.lang = "zh-CN";
  engine.interimResults = true;
  engine.continuous = false;
  voicePrefix = input.value;
  engine.onresult = (event) => {
    let spoken = "";
    for (let i = 0; i < event.results.length; i += 1) {
      spoken += event.results[i][0].transcript;
    }
    const joiner = voicePrefix && !/[\s，。！？、]$/.test(voicePrefix) ? "，" : "";
    input.value = `${voicePrefix}${joiner}${spoken}`;
  };
  engine.onerror = (event) => {
    listening.value = false;
    const reason = {
      "not-allowed": "没有麦克风权限，请在浏览器里允许使用麦克风",
      "service-not-allowed": "浏览器禁止了语音识别",
      network: "语音识别服务连不上",
      "no-speech": "没有听到声音，请再试一次",
    }[event.error];
    if (reason) ElMessage.warning(reason);
  };
  engine.onend = () => {
    listening.value = false;
  };
  listening.value = true;
  try {
    engine.start();
  } catch {
    listening.value = false;
    ElMessage.warning("语音输入暂时无法开始");
  }
}

async function send() {
  const text = input.value.trim();
  stopVoice();
  if (!text || loading.value) return;
  if (!activeId.value) await createChat();
  const conversationId = activeId.value;
  if (!conversationId) return;
  messages.value.push({ role: "user", text });
  input.value = "";
  drafts[conversationId] = "";
  loading.value = true;
  const bot = { role: "bot", text: "", cards: [] };
  messages.value.push(bot);
  await scrollLog();
  let currentSlots = {};
  try {
    await chatStream(
      text,
      `c${conversationId}`,
      (event, data) => {
        if (event === "slot") currentSlots = data.slots || {};
        if (event === "delta") bot.text += data.content || "";
        if (event === "card") {
          bot.cards.push({ ...data, slots: data.slots || currentSlots });
        }
        if (event === "error") bot.text += data.message || "出错了";
        scrollLog();
      },
      provider.value,
      conversationId,
    );
  } catch (e) {
    bot.text = e.message || "对话失败";
  } finally {
    try {
      await syncActive();
    } finally {
      loading.value = false;
      await scrollLog();
    }
  }
}

onMounted(loadSessions);
onBeforeUnmount(stopVoice);
</script>

<template>
  <div class="chat-shell" :class="{ collapsed: !sidebarOpen }">
    <div v-show="sidebarOpen" class="chat-side">
      <el-input v-model="keyword" placeholder="搜索对话" clearable :prefix-icon="'Search'" />
      <el-button type="primary" style="width: 100%" :disabled="loading" @click="createChat">新对话</el-button>
      <div v-if="historyError" class="error-text">{{ historyError }}</div>
      <div v-if="!ready" class="state">正在加载聊天记录...</div>
      <div v-else class="chat-side-list">
        <div
          v-for="item in visibleSessions"
          :key="item.id"
          class="chat-item"
          :class="{ active: item.id === activeId }"
          @click="openSession(item.id)"
        >
          <div class="chat-item-title">{{ item.title }}</div>
          <div class="chat-item-meta">
            <span>{{ formatTime(item.updated_at) }}</span>
            <el-button link type="danger" size="small" :disabled="loading" @click.stop="removeSession(item)">
              删除
            </el-button>
          </div>
        </div>
        <div v-if="!sessions.length" class="state">还没有聊天记录</div>
        <div v-else-if="!visibleSessions.length" class="state">没有匹配的对话</div>
      </div>
    </div>

    <div class="chat-main">
      <div class="chat-main-head">
        <el-button text :icon="sidebarOpen ? 'Fold' : 'Expand'" @click="sidebarOpen = !sidebarOpen">
          {{ sidebarOpen ? "隐藏侧边栏" : "展开侧边栏" }}
        </el-button>
        <span class="chat-title">对话预约</span>
      </div>

      <div class="chat-log" ref="logEl">
        <div v-for="(m, idx) in messages" :key="m.id || idx" class="msg" :class="m.role">
          <el-avatar v-if="m.role === 'user'" :size="36" class="msg-avatar" :src="avatarSrc" />
          <el-avatar v-else :size="36" class="msg-avatar" style="background:#e8f0fe;color:#1f6feb">AI</el-avatar>
          <div class="msg-body">
            <div class="msg-name">{{ m.role === 'user' ? '我' : 'AI 助手' }}</div>
            <div class="bubble" :class="m.role === 'user' ? 'user' : 'bot'">
              <div>{{ m.text }}</div>
              <div v-if="m.cards?.length" class="recommend-grid">
                <template v-for="(card, cidx) in m.cards" :key="cidx">
                  <template v-if="card.type === 'recommend'">
                    <el-card v-for="item in card.items" :key="item.room_id" shadow="hover">
                      <template #header>
                        <span style="font-weight: 500">{{ item.room_name }}</span>
                      </template>
                      <div class="muted">
                        {{ item.campus }} {{ item.building }}{{ item.floor }} · 容量 {{ item.capacity }}
                        <template v-if="item.equipment?.projector"> · 投影</template>
                        <template v-if="item.equipment?.video"> · 视频</template>
                        <template v-if="item.equipment?.microphone"> · 话筒</template>
                      </div>
                      <div class="muted">{{ item.reason }}</div>
                      <div class="muted" style="margin: 6px 0">{{ item.start_at }} ~ {{ item.end_at }}</div>
                      <el-button
                        type="primary"
                        @click="goConfirm({ ...item, people: card.slots?.people || 1 })"
                      >
                        就这间
                      </el-button>
                    </el-card>
                  </template>
                  <el-card v-else shadow="hover">
                    <div>{{ card.type === "form_fallback" ? "信息不足，建议改用表单" : "暂无合适房间" }}</div>
                    <el-button style="margin-top: 8px" @click="goForm(card.slots)">打开表单</el-button>
                  </el-card>
                </template>
              </div>
            </div>
          </div>
        </div>
      </div>

      <el-input
        v-model="input"
        type="textarea"
        :rows="3"
        placeholder="例如：帮我约明天下午，8个人，要投影，大概一小时"
        @keydown.ctrl.enter="send"
      />
      <div class="send-row">
        <el-button :type="listening ? 'danger' : 'default'" :disabled="loading" @click="toggleVoice">
          <el-icon><Microphone /></el-icon>
          {{ listening ? "正在听" : "语音" }}
        </el-button>
        <el-button type="primary" style="min-width: 96px" :loading="loading" :disabled="!activeId" @click="send">
          {{ loading ? "思考中..." : "发送" }}
        </el-button>
        <el-dropdown trigger="click" @command="chooseModel">
          <el-button :disabled="loading">
            {{ currentModel.label }}
            <el-icon class="el-icon--right"><ArrowDown /></el-icon>
          </el-button>
          <template #dropdown>
            <el-dropdown-menu>
              <el-dropdown-item v-for="item in models" :key="item.id" :command="item.id">
                {{ item.label }}
              </el-dropdown-item>
            </el-dropdown-menu>
          </template>
        </el-dropdown>
      </div>
    </div>
  </div>
</template>
