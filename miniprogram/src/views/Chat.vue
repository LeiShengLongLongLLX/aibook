<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, reactive, ref } from "vue";
import { confirmAction, displayDateTime, formatRange, useRouter } from "../platform";
import { api, assetUrl, chatStream, getUserCache } from "../api";

defineOptions({ options: { styleIsolation: "apply-shared" } });

const router = useRouter();
const user = ref(getUserCache());
const avatarSrc = computed(() => assetUrl(user.value?.avatar_url) || "/static/default-avatar.svg");
const input = ref("");
const listening = ref(false);
let speechManager = null;
let voicePrefix = "";
const messages = ref([]);
const sessions = ref([]);
const activeId = ref(null);
const loading = ref(false);
const ready = ref(false);
const historyError = ref("");
const scrollTop = ref(0);
const keyword = ref("");
const desktopWidth = (uni.getWindowInfo?.() || uni.getSystemInfoSync()).windowWidth >= 800;
const sidebarOpen = ref(desktopWidth);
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

function toggleSidebar() {
  sidebarOpen.value = !sidebarOpen.value;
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
  const time = displayDateTime(value);
  return time ? `${time.slice(5, 7)}月${time.slice(8, 10)}日 ${time.slice(11, 16)}` : "";
}

async function scrollLog() {
  await nextTick();
  scrollTop.value += 10000;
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
  if (loading.value) return;
  if (!force && !desktopWidth) sidebarOpen.value = false;
  if (!force && id === activeId.value) return;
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
    if (!desktopWidth) sidebarOpen.value = false;
    await scrollLog();
  } catch (e) {
    historyError.value = e.message || "无法新建对话";
  }
}

async function removeSession(item) {
  if (loading.value) return;
  if (!await confirmAction("删除这条聊天记录？")) return;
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

function goConfirm(item, people) {
  router.push("/bookings/new", {
    room_id: item.room_id, start_at: item.start_at, end_at: item.end_at, people: people || 1, source: "chat",
  });
}

function goForm(slots = {}) {
  router.push("/bookings/new", { ...slots, need_projector: slots.need_projector ? "1" : "0" });
}

function applySpeech(spoken) {
  if (!spoken) return;
  const joiner = voicePrefix && !/[\s，。！？、]$/.test(voicePrefix) ? "，" : "";
  input.value = `${voicePrefix}${joiner}${spoken}`;
}

function speechPlugin() {
  try {
    return typeof requirePlugin === "function" ? requirePlugin("WechatSI") : null;
  } catch {
    return null;
  }
}

function stopVoice() {
  if (listening.value) speechManager?.stop();
}

function toggleVoice() {
  if (loading.value) return;
  if (listening.value) {
    stopVoice();
    return;
  }
  const plugin = speechPlugin();
  if (!plugin?.getRecordRecognitionManager) {
    uni.showToast({ title: "当前微信环境不能把语音转成文字", icon: "none" });
    return;
  }
  const manager = plugin.getRecordRecognitionManager();
  speechManager = manager;
  voicePrefix = input.value;
  manager.onRecognize = (result) => applySpeech(result.result || "");
  manager.onStop = (result) => {
    listening.value = false;
    applySpeech(result.result || "");
  };
  manager.onError = () => {
    listening.value = false;
    uni.showToast({ title: "语音识别失败，请改用文字输入", icon: "none" });
  };
  listening.value = true;
  manager.start({ duration: 60000, lang: "zh_CN" });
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
  const bot = reactive({ role: "bot", text: "", cards: [] });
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
  loadSessions();
  api.me().then((me) => { user.value = me; }).catch(() => {});
});
onBeforeUnmount(stopVoice);
</script>

<template>
  <view class="chat-layout" :class="{ collapsed: !sidebarOpen }" @click="closeModelMenu">
    <view v-show="sidebarOpen" class="chat-sidebar">
      <view class="search-control">
        <image class="ui-icon" src="/static/icons/search.svg" mode="aspectFit" />
        <input v-model="keyword" confirm-type="search" placeholder="搜索对话" />
        <button v-if="keyword" class="text-link" @click="keyword = ''">清除</button>
      </view>
      <button class="btn full-width" :disabled="loading" @click="createChat">新对话</button>
      <view v-if="!ready" class="muted">正在加载聊天记录...</view>
      <scroll-view v-else scroll-y class="chat-list">
        <view
          v-for="item in visibleSessions"
          :key="item.id"
          class="chat-item"
          :class="{ active: item.id === activeId }"
          @click="openSession(item.id)"
        >
          <view class="chat-item-title">{{ item.title }}</view>
          <view class="chat-item-meta">
            <text class="muted">{{ formatTime(item.updated_at) }}</text>
            <button
              class="text-link danger-link"
              :disabled="loading"
              @click.stop="removeSession(item)"
            >
              删除
            </button>
          </view>
        </view>
        <view v-if="!sessions.length" class="muted">还没有聊天记录</view>
        <view v-else-if="!visibleSessions.length" class="muted">没有匹配的对话</view>
      </scroll-view>
    </view>

    <view class="chat-main">
      <view class="chat-main-head">
        <button class="text-link chat-toggle" @click="toggleSidebar">
          <image class="ui-icon" :src="sidebarOpen ? '/static/icons/fold.svg' : '/static/icons/expand.svg'" mode="aspectFit" />
          {{ sidebarOpen ? '隐藏侧边栏' : '展开侧边栏' }}
        </button>
        <view class="chat-title">对话预约</view>
      </view>
      <view v-if="historyError" class="error">{{ historyError }}</view>
      <scroll-view class="chat-log" scroll-y :scroll-top="scrollTop" :show-scrollbar="false">
        <view v-for="(m, idx) in messages" :key="m.id ?? 'local-' + idx" class="msg" :class="m.role">
          <image v-if="m.role === 'user'" class="msg-avatar user" :src="avatarSrc" mode="aspectFill" />
          <view v-else class="msg-avatar">AI</view>
          <view class="msg-body">
            <view class="msg-name">{{ m.role === 'user' ? '我' : 'AI 助手' }}</view>
            <view class="bubble" :class="m.role">
              <view>{{ m.text }}</view>
              <view v-if="m.cards?.length" class="cards">
                <template v-for="(card, cidx) in m.cards" :key="cidx">
                  <view v-if="card.type === 'recommend'" class="grid">
                    <view v-for="item in card.items" :key="item.room_id" class="card">
                      <view class="card-head">{{ item.room_name }}</view>
                      <view class="muted">
                        {{ item.campus }} {{ item.building }}{{ item.floor }} · 容量 {{ item.capacity }}
                        <text v-if="item.equipment?.projector"> · 投影</text>
                        <text v-if="item.equipment?.video"> · 视频</text>
                        <text v-if="item.equipment?.microphone"> · 话筒</text>
                      </view>
                      <view class="muted">{{ item.reason }}</view>
                      <view class="muted">{{ formatRange(item.start_at, item.end_at) }}</view>
                      <button class="btn card-action" @click="goConfirm(item, card.slots?.people)">就这间</button>
                    </view>
                  </view>
                  <view v-else-if="card.type === 'booked'" class="card">
                    <view class="card-head">已提交预约 #{{ card.booking_id }} {{ card.room_name }}</view>
                    <view class="muted">{{ formatRange(card.start_at, card.end_at) }}</view>
                    <button class="btn card-action" @click="router.push('/bookings')">查看我的预约</button>
                  </view>
                  <view v-else class="card">
                    <view>{{ card.type === 'form_fallback' ? '信息不足，建议改用表单' : '暂无合适房间' }}</view>
                    <button class="btn ghost card-action" @click="goForm(card.slots)">打开表单</button>
                  </view>
                </template>
              </view>
            </view>
          </view>
        </view>
      </scroll-view>
      <view class="field">
        <textarea
          class="field-input chat-composer"
          v-model="input"
          :maxlength="-1"
          placeholder="例如：帮我约明天下午，8个人，要投影，大概一小时"
        />
      </view>
      <view class="send-row">
        <button class="btn ghost send-button" :class="{ danger: listening }" :disabled="loading" @click="toggleVoice">
          {{ listening ? "正在听" : "语音" }}
        </button>
        <button class="btn send-button" :loading="loading" :disabled="loading || !activeId" @click="send">
          {{ loading ? "思考中..." : "发送" }}
        </button>
        <view class="model-picker" @click.stop>
          <button
            class="model-btn"
            :class="{ open: modelOpen }"
            :disabled="loading"
            @click="modelOpen = !modelOpen"
          >
            {{ currentModel.label }}
            <text class="caret"></text>
          </button>
          <view v-if="modelOpen" class="model-menu">
            <button
              v-for="item in models"
              :key="item.id"
              :class="{ active: provider === item.id }"
              @click="chooseModel(item.id)"
            >
              {{ item.label }}
            </button>
          </view>
        </view>
      </view>
    </view>
  </view>
</template>
