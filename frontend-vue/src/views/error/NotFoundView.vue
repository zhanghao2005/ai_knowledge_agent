<script setup lang="ts">
import { NResult, NButton } from "naive-ui";
import { useRouter } from "vue-router";

const router = useRouter();
</script>

<template>
  <div class="error-page">
    <NResult status="404" title="页面不存在" description="请检查链接是否正确">
      <template #footer>
        <NButton type="primary" @click="router.push('/chat')">
          返回对话
        </NButton>
      </template>
    </NResult>
  </div>
</template>

<style scoped>
.error-page {
  display: flex;
  align-items: center;
  justify-content: center;
  height: 100%;
}
</style>
