<script setup lang="ts">
</script>

<template>
  <div class="auth-layout">
    <div class="auth-bg-decor" />
    <slot />
  </div>
</template>

<style scoped>
.auth-layout {
  height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  background: linear-gradient(160deg, #E8F5EE 0%, #D4EDDF 25%, #C8E8D5 50%, #B8D8C8 75%, #A8D0B8 100%);
  position: relative;
  overflow: hidden;
}

.auth-bg-decor {
  position: absolute;
  top: -120px;
  right: -120px;
  width: 500px;
  height: 500px;
  border-radius: 50%;
  background: radial-gradient(circle, rgba(255,255,255,0.4) 0%, transparent 70%);
  pointer-events: none;
}

.auth-bg-decor::after {
  content: '';
  position: absolute;
  bottom: -80px;
  left: -80px;
  width: 300px;
  height: 300px;
  border-radius: 50%;
  background: radial-gradient(circle, rgba(255,255,255,0.3) 0%, transparent 70%);
}
</style>
