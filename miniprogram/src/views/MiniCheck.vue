<script setup>
defineOptions({ options: { styleIsolation: "apply-shared" } });
defineProps({ modelValue: Boolean, label: { type: String, required: true } });
const emit = defineEmits(["update:modelValue"]);
</script>

<template>
  <checkbox-group @change="emit('update:modelValue', $event.detail.value.length > 0)">
    <label class="native-check">
      <checkbox value="checked" :checked="modelValue" color="#1f6feb" />
      <text>{{ label }}</text>
    </label>
  </checkbox-group>
</template>
