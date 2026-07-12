<script setup lang="ts">
import { computed } from "vue";
import { useRoute } from "vue-router";
import {
  NConfigProvider,
  NMessageProvider,
  NNotificationProvider,
  NDialogProvider,
  zhCN,
  dateZhCN,
} from "naive-ui";
import { themeOverrides } from "@/styles/theme";
import AuthLayout from "@/layouts/AuthLayout.vue";
import DefaultLayout from "@/layouts/DefaultLayout.vue";

const route = useRoute();
const isGuest = computed(() => route.meta.guest === true);
</script>

<template>
  <NConfigProvider
    :theme-overrides="themeOverrides"
    :locale="zhCN"
    :date-locale="dateZhCN"
  >
    <NNotificationProvider>
      <NMessageProvider>
        <NDialogProvider>
          <AuthLayout v-if="isGuest">
            <router-view />
          </AuthLayout>
          <DefaultLayout v-else>
            <router-view />
          </DefaultLayout>
        </NDialogProvider>
      </NMessageProvider>
    </NNotificationProvider>
  </NConfigProvider>
</template>
