<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref } from "vue";
import { useRouter } from "vue-router";
import { api, chatStream } from "../api";

const router = useRouter();
const input = ref("");
const messages = ref([]);
const sessions = ref([]);
const activeId = ref(null);
const loading = ref(false);
const ready = ref(false);
const historyError = ref("");
const logEl = ref(null);
const keyword = ref("");
const searchOpen = ref(false);
const searchEl = ref(null);
const sidebarOpen = ref(true);
const visibleSessions = computed(() => {
  const query = keyword.value.trim().toLowerCase();
  if (!query) return sessions.value;
  return sessions.value.filter((item) => (item.title || "").toLowerCase().includes(query));
});
const drafts = {};
const provider = ref("deepseek");
const modelOpen = ref(false);
const models = [
  { id: "deepseek", label: "DeepSeek" },
  { id: "qwen", label: "Qwen" },
  { id: "kimi", label: "Kimi" },
];
const currentModel = computed(() => models.find((item) => item.id === provider.value) || models[0]);

function chooseModel(id) {
  provider.value = id;
  modelOpen.value = false;
}

function closeModelMenu() {
  modelOpen.value = false;
}

async function toggleSearch() {
  searchOpen.value = !searchOpen.value;
  if (!searchOpen.value) {
    keyword.value = "";
    return;
  }
  await nextTick();
  searchEl.value?.focus();
}

function toggleSidebar() {
  sidebarOpen.value = !sidebarOpen.value;
  if (!sidebarOpen.value) {
    searchOpen.value = false;
    keyword.value = "";
  }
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
    current &&
    current.title === "新对话" &&
    !messages.value.some((item) => item.role === "user");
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
  if (!window.confirm("删除这条聊天记录？")) return;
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

async function send() {
  const text = input.value.trim();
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

onMounted(() => {
  document.addEventListener("click", closeModelMenu);
  loadSessions();
});
onBeforeUnmount(() => document.removeEventListener("click", closeModelMenu));
</script>

<template>
  <div class="chat-layout" :class="{ collapsed: !sidebarOpen }">
    <aside v-show="sidebarOpen" class="panel chat-sidebar">
      <div class="chat-side-head">
        <h3 class="chat-side-title">聊天记录</h3>
        <div class="chat-tool-row">
          <button
            class="chat-icon-btn"
            :class="{ active: searchOpen }"
            type="button"
            data-tip="搜索对话"
            aria-label="搜索对话"
            @click="toggleSearch"
          >
            <svg viewBox="0 0 24 24" aria-hidden="true">
              <circle cx="10.5" cy="10.5" r="6.25" />
              <path d="M15.2 15.2 20 20" />
            </svg>
          </button>
          <button
            class="chat-icon-btn"
            type="button"
            data-tip="隐藏侧边栏"
            aria-label="隐藏侧边栏"
            @click="toggleSidebar"
          >
            <svg viewBox="0 0 24 24" aria-hidden="true">
              <rect x="3.5" y="4.5" width="7" height="15" rx="1.5" />
              <rect x="13.5" y="4.5" width="7" height="15" rx="1.5" />
            </svg>
          </button>
        </div>
      </div>
      <div v-if="searchOpen" class="chat-search-pop">
        <input ref="searchEl" v-model="keyword" type="search" placeholder="搜索对话" />
      </div>
      <button class="btn chat-new" type="button" :disabled="loading" @click="createChat">新对话</button>
      <div v-if="historyError" class="error">{{ historyError }}</div>
      <div v-if="!ready" class="muted">正在加载聊天记录...</div>
      <div v-else class="chat-list">
        <div
          v-for="item in visibleSessions"
          :key="item.id"
          class="chat-item"
          :class="{ active: item.id === activeId }"
          role="button"
          tabindex="0"
          @click="openSession(item.id)"
          @keydown.enter="openSession(item.id)"
        >
          <div class="chat-item-title">{{ item.title }}</div>
          <div class="chat-item-meta">
            <span class="muted">{{ formatTime(item.updated_at) }}</span>
            <button
              class="text-link"
              type="button"
              :disabled="loading"
              @click.stop="removeSession(item)"
              @keydown.stop
            >
              删除
            </button>
          </div>
        </div>
        <div v-if="!sessions.length" class="muted">还没有聊天记录</div>
        <div v-else-if="!visibleSessions.length" class="muted">没有匹配的对话</div>
      </div>
    </aside>

    <div class="panel chat-main">
      <div class="chat-main-head">
        <button
          v-if="!sidebarOpen"
          class="chat-icon-btn"
          type="button"
          data-tip="展开侧边栏"
          aria-label="展开侧边栏"
          @click="toggleSidebar"
        >
          <svg viewBox="0 0 24 24" aria-hidden="true">
            <rect x="3.5" y="4.5" width="7" height="15" rx="1.5" />
            <rect x="13.5" y="4.5" width="7" height="15" rx="1.5" />
          </svg>
        </button>
        <h3>对话预约</h3>
      </div>
      <div class="chat-log" ref="logEl">
        <div v-for="(m, idx) in messages" :key="m.id || idx" class="bubble" :class="m.role">
          <div>{{ m.text }}</div>
          <div v-if="m.cards?.length" class="cards">
            <template v-for="(card, cidx) in m.cards" :key="cidx">
              <div v-if="card.type === 'recommend'" class="grid">
                <div v-for="item in card.items" :key="item.room_id" class="card">
                  <h4>{{ item.room_name }}</h4>
                  <div class="muted">
                    {{ item.campus }} {{ item.building }}{{ item.floor }} · 容量 {{ item.capacity }}
                    <template v-if="item.equipment?.projector"> · 投影</template>
                    <template v-if="item.equipment?.video"> · 视频</template>
                    <template v-if="item.equipment?.microphone"> · 话筒</template>
                  </div>
                  <div>{{ item.reason }}</div>
                  <div class="muted" style="margin: 6px 0">
                    {{ item.start_at }} ~ {{ item.end_at }}
                  </div>
                  <button
                    class="btn"
                    @click="
                      goConfirm({
                        ...item,
                        people: card.slots?.people || 1,
                      })
                    "
                  >
                    就这间
                  </button>
                </div>
              </div>
              <div v-else-if="card.type === 'booked'" class="card">
                <div>已提交预约 #{{ card.booking_id }} {{ card.room_name }}</div>
                <div class="muted" style="margin: 6px 0">{{ card.start_at }} ~ {{ card.end_at }}</div>
                <button class="btn" @click="router.push('/bookings')">查看我的预约</button>
              </div>
              <div v-else class="card">
                <div>{{ card.type === "form_fallback" ? "信息不足，建议改用表单" : "暂无合适房间" }}</div>
                <button class="btn ghost" style="margin-top: 8px" @click="goForm(card.slots)">
                  打开表单
                </button>
              </div>
            </template>
          </div>
        </div>
      </div>
      <div class="field">
        <textarea
          v-model="input"
          rows="3"
          placeholder="例如：帮我约明天下午，8个人，要投影，大概一小时"
          @keydown.ctrl.enter="send"
        />
      </div>
      <div class="send-row">
        <button class="btn" :disabled="loading || !activeId" @click="send">
          {{ loading ? "思考中..." : "发送" }}
        </button>
        <div class="model-picker" @click.stop>
          <button
            type="button"
            class="model-btn"
            :class="{ open: modelOpen }"
            :disabled="loading"
            @click="modelOpen = !modelOpen"
          >
            {{ currentModel.label }}
            <span class="caret" aria-hidden="true"></span>
          </button>
          <div v-if="modelOpen" class="model-menu">
            <button
              v-for="item in models"
              :key="item.id"
              type="button"
              :class="{ active: provider === item.id }"
              @click="chooseModel(item.id)"
            >
              {{ item.label }}
            </button>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>
