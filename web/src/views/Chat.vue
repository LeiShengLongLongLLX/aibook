<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref } from "vue";
import { useRouter } from "vue-router";
import { chatStream } from "../api";

const router = useRouter();
const input = ref("帮我约明天下午，8个人，要投影，大概一小时");
const messages = ref([
  {
    role: "bot",
    text: "你好，我是会议室助手。直接说需求即可，例如：帮我约明天下午，8 个人，要投影，一小时。",
  },
]);
const loading = ref(false);
const sessionId = ref("web-demo");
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

onMounted(() => document.addEventListener("click", closeModelMenu));
onBeforeUnmount(() => document.removeEventListener("click", closeModelMenu));

function goConfirm(item) {
  const q = new URLSearchParams({
    room_id: item.room_id,
    start_at: item.start_at,
    end_at: item.end_at,
    people: String(item.people || ""),
    source: "chat",
  });
  // people may come from slots on parent card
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
  messages.value.push({ role: "user", text });
  input.value = "";
  loading.value = true;
  const bot = { role: "bot", text: "", cards: [] };
  messages.value.push(bot);
  let currentSlots = {};
  try {
    await chatStream(
      text,
      sessionId.value,
      (event, data) => {
        if (event === "slot") currentSlots = data.slots || {};
        if (event === "delta") bot.text += data.content || "";
        if (event === "card") {
          bot.cards.push({ ...data, slots: data.slots || currentSlots });
        }
        if (event === "error") bot.text += data.message || "出错了";
      },
      provider.value,
    );
  } catch (e) {
    bot.text = e.message || "对话失败";
  } finally {
    loading.value = false;
    await nextTick();
  }
}
</script>

<template>
  <div class="panel">
    <h3>对话预约</h3>
    <div class="chat-log">
      <div v-for="(m, idx) in messages" :key="idx" class="bubble" :class="m.role">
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
            <div v-else class="card">
              <div>{{ card.type === 'form_fallback' ? '信息不足，建议改用表单' : '暂无合适房间' }}</div>
              <button class="btn ghost" style="margin-top: 8px" @click="goForm(card.slots)">
                打开表单
              </button>
            </div>
          </template>
        </div>
      </div>
    </div>
    <div class="field">
      <textarea v-model="input" rows="3" @keydown.ctrl.enter="send" />
    </div>
    <div class="send-row">
      <button class="btn" :disabled="loading" @click="send">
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
</template>
