<script setup>
import { computed, ref } from "vue";

defineOptions({ options: { styleIsolation: "apply-shared" } });

const props = defineProps({
  modelValue: { required: true },
  options: { type: Array, required: true },
  filterable: { type: Boolean, default: false },
});
const emit = defineEmits(["update:modelValue"]);
const index = computed(() => Math.max(0, props.options.findIndex((item) => item.value === props.modelValue)));
const open = ref(false);
const search = ref("");
const matches = computed(() => {
  const query = search.value.trim().toLowerCase();
  return props.options.filter((item) => item.label.toLowerCase().includes(query));
});

function choose(item) {
  emit("update:modelValue", item.value);
  open.value = false;
}

function change(event) {
  const item = props.options[Number(event.detail.value)];
  if (item) choose(item);
}
</script>

<template>
  <view>
    <view v-if="filterable" class="picker-value" @click="search = ''; open = true">
      <text>{{ options[index]?.label }}</text><text class="picker-chevron">⌄</text>
    </view>
    <picker v-else :range="options" range-key="label" :value="index" @change="change">
      <view class="picker-value">{{ options[index]?.label }}<text class="picker-chevron">⌄</text></view>
    </picker>
    <view v-if="open" class="select-backdrop" @click="open = false">
      <view class="select-panel" @click.stop>
        <input class="field-input" v-model="search" placeholder="搜索会议室" confirm-type="search" />
        <scroll-view scroll-y class="select-results">
          <button v-for="item in matches" :key="item.value" class="select-option"
            :class="{ active: item.value === modelValue }" @click="choose(item)">{{ item.label }}</button>
          <view v-if="!matches.length" class="state">没有匹配的会议室</view>
        </scroll-view>
        <button class="btn ghost full-width" @click="open = false">取消</button>
      </view>
    </view>
  </view>
</template>
