<script setup>
defineOptions({ options: { styleIsolation: "apply-shared" } });
defineProps({
  modelValue: { type: String, required: true },
  items: { type: Array, required: true },
  stretch: { type: Boolean, default: false },
});
const emit = defineEmits(["update:modelValue"]);
</script>

<template>
  <view class="tab-bar" :class="{ 'tab-stretch': stretch }">
    <button v-for="item in items" :key="item.value" class="tab-button"
      :class="{ active: item.value === modelValue }" @click="emit('update:modelValue', item.value)">
      {{ item.label }}
    </button>
  </view>
</template>
