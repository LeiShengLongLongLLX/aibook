<script setup>
import { ref } from "vue";

defineOptions({ options: { styleIsolation: "apply-shared" } });
defineProps({
  modelValue: { type: String, required: true },
  placeholder: { type: String, default: "" },
  confirmType: { type: String, default: "done" },
});
const emit = defineEmits(["update:modelValue", "confirm"]);
const visible = ref(false);
</script>

<template>
  <view class="password-control">
    <input class="field-input" :password="!visible" :value="modelValue" :placeholder="placeholder"
      :confirm-type="confirmType" maxlength="64" @input="emit('update:modelValue', $event.detail.value)" @confirm="emit('confirm')" />
    <button class="text-link" @click="visible = !visible">{{ visible ? '隐藏' : '显示' }}</button>
  </view>
</template>
