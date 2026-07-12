<script setup lang="ts">
import { NResult, NButton } from "naive-ui";
import { useRouter } from "vue-router";

const router = useRouter();
</script>

<template>
  <div class="error-page">
    <NResult
      status="403"
      title="无权访问"
      description="你没有权限查看此页面，请联系管理员"
    >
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
