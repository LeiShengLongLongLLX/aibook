<script setup>
defineOptions({ options: { styleIsolation: "apply-shared" } });
const props = defineProps({
  modelValue: { type: Number, required: true },
  min: { type: Number, required: true },
  max: { type: Number, required: true },
  step: { type: Number, default: 1 },
});
const emit = defineEmits(["update:modelValue"]);

function update(value) {
  const result = Number(value);
  if (value !== "" && Number.isInteger(result)) emit("update:modelValue", result);
}

function clamp(value) {
  const numeric = Number(value) || props.min;
  const rounded = props.min + Math.round((numeric - props.min) / props.step) * props.step;
  return Math.max(props.min, Math.min(props.max, rounded));
}
</script>

<template>
  <view class="number-field">
    <button aria-label="减少" :disabled="modelValue <= min" @click="emit('update:modelValue', clamp(modelValue - step))">−</button>
    <input type="number" :value="modelValue" maxlength="3" @input="update($event.detail.value)"
      @blur="emit('update:modelValue', clamp($event.detail.value))" />
    <button aria-label="增加" :disabled="modelValue >= max" @click="emit('update:modelValue', clamp(modelValue + step))">+</button>
  </view>
</template>
