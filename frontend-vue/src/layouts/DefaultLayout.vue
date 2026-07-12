<script setup lang="ts">
import { ref, computed, h, onMounted, onUnmounted } from "vue";
import {
  NLayout,
  NLayoutHeader,
  NLayoutSider,
  NLayoutContent,
  NMenu,
  NButton,
  NTag,
  NAvatar,
  NDropdown,
  NSpace,
  NIcon,
} from "naive-ui";
import { useRouter, useRoute } from "vue-router";
import { useAuthStore } from "@/stores/auth";
import { getMenuByRole, type MenuItem } from "@/utils/constants";
import {
  ChatbubblesOutline,
  BookOutline,
  HardwareChipOutline,
  PeopleOutline,
  GitNetworkOutline,
  LogOutOutline,
  MenuOutline,
  ChevronBackOutline,
} from "@vicons/ionicons5";

const router = useRouter();
const route = useRoute();
const auth = useAuthStore();

const collapsed = ref(false);
const isMobile = ref(false);

function checkMobile() {
  isMobile.value = window.innerWidth < 768;
  if (isMobile.value) collapsed.value = true;
}

onMounted(() => {
  checkMobile();
  window.addEventListener("resize", checkMobile);
});

onUnmounted(() => {
  window.removeEventListener("resize", checkMobile);
});

const iconMap: Record<string, unknown> = {
  chat: ChatbubblesOutline,
  bookshelf: BookOutline,
  robot: HardwareChipOutline,
  people: PeopleOutline,
  organization: GitNetworkOutline,
};

const menuItems = computed(() => getMenuByRole(auth.user?.role || "editor"));

function renderIcon(icon: string) {
  const component = iconMap[icon] || iconMap.chat;
  return () => h(NIcon, null, { default: () => h(component as never) });
}

const activeKey = computed(() => {
  const path = route.path;
  for (const item of menuItems.value) {
    if (path === item.path || path.startsWith(item.path + "/")) return item.path;
  }
  return null;
});

function onMenuClick(key: string) {
  router.push(key);
  if (isMobile.value) collapsed.value = true;
}

function handleLogout() {
  auth.logout();
}

function toggleCollapsed() {
  collapsed.value = !collapsed.value;
}
</script>

<template>
  <NLayout has-sider position="absolute" style="height: 100%">
    <!-- 移动端遮罩 -->
    <div
      v-if="isMobile && !collapsed"
      class="mobile-overlay"
      @click="collapsed = true"
    />

    <!-- 侧边栏 -->
    <NLayoutSider
      bordered
      :width="240"
      :collapsed-width="0"
      :collapsed="collapsed"
      :show-trigger="false"
      class="sidebar-sider"
      :class="{ 'sidebar-mobile': isMobile }"
      :native-srollbar="false"
    >
      <div class="sidebar-header">
        <div class="sidebar-logo">
          <span class="logo-icon">🌱</span>
          <span class="logo-text">小浩公司知识库助手</span>
        </div>
      </div>
      <NMenu
        :value="activeKey"
        :options="
          menuItems.map((m: MenuItem) => ({
            label: m.label,
            key: m.path,
            icon: renderIcon(m.icon),
          }))
        "
        @update:value="onMenuClick"
      />
      <div class="sidebar-footer">
        <NDropdown
          trigger="click"
          :options="[
            { label: '退出登录', key: 'logout', icon: () => h(NIcon, null, { default: () => h(LogOutOutline) }) },
          ]"
          @select="handleLogout"
        >
          <div class="sidebar-user">
            <NAvatar :size="34" class="user-avatar">
              {{ auth.user?.username?.charAt(0)?.toUpperCase() || "U" }}
            </NAvatar>
            <div class="user-info">
              <span class="user-name">{{ auth.user?.username }}</span>
              <NTag :bordered="false" size="tiny" class="user-role-tag">
                {{ auth.isAdmin ? "系统管理员" : auth.isDeptAdmin ? "部门部长" : "员工" }}
              </NTag>
            </div>
          </div>
        </NDropdown>
      </div>
    </NLayoutSider>

    <!-- 主区域 -->
    <NLayout>
      <!-- 顶栏 -->
      <NLayoutHeader bordered class="app-header">
        <div class="header-row">
          <div class="header-left">
            <NButton
              quaternary
              size="medium"
              @click="toggleCollapsed"
              class="collapse-btn"
            >
              <NIcon :size="20">
                <MenuOutline v-if="collapsed" />
                <ChevronBackOutline v-else />
              </NIcon>
            </NButton>
          </div>
          <NSpace align="center" :size="12" />
        </div>
      </NLayoutHeader>

      <!-- 内容 -->
      <NLayoutContent :native-scrollbar="false" class="app-content">
        <router-view />
      </NLayoutContent>
    </NLayout>
  </NLayout>
</template>

<style scoped>
/* 侧边栏 */
.sidebar-sider {
  background: var(--bg-sidebar) !important;
  transition: all 0.3s ease;
  position: fixed !important;
  top: 0;
  left: 0;
  bottom: 0;
  z-index: 100;
}

.sidebar-sider.sidebar-mobile {
  box-shadow: 4px 0 20px rgba(0, 0, 0, 0.15);
}

.sidebar-header {
  height: 64px;
  display: flex;
  align-items: center;
  padding: 0 20px;
  border-bottom: 1px solid var(--border-light);
}

.sidebar-logo {
  display: flex;
  align-items: center;
  gap: 10px;
}

.logo-icon {
  font-size: 22px;
}

.logo-text {
  font-size: 17px;
  font-weight: 700;
  background: linear-gradient(135deg, #7EC8A3 0%, #5A9E7E 100%);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
  white-space: nowrap;
}

.sidebar-footer {
  padding: 12px 16px;
  border-top: 1px solid var(--border-light);
}

.sidebar-user {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 8px 10px;
  border-radius: 10px;
  cursor: pointer;
  transition: background var(--transition);
}

.sidebar-user:hover {
  background: rgba(126, 200, 163, 0.1);
}

.user-avatar {
  background: linear-gradient(135deg, #7EC8A3, #69B591) !important;
  color: #fff !important;
  flex-shrink: 0;
}

.user-info {
  display: flex;
  flex-direction: column;
  gap: 2px;
  min-width: 0;
}

.user-name {
  font-size: 13px;
  font-weight: 600;
  color: var(--text-primary);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.user-role-tag {
  font-size: 11px;
}

/* 移动端遮罩 */
.mobile-overlay {
  position: fixed;
  inset: 0;
  background: rgba(0, 0, 0, 0.4);
  z-index: 99;
}

/* 顶栏 */
.app-header {
  background: rgba(255, 255, 255, 0.75) !important;
  backdrop-filter: blur(12px);
  -webkit-backdrop-filter: blur(12px);
  height: 56px;
  padding: 0 16px;
  border-bottom: 1px solid var(--border-light) !important;
}

.header-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  height: 100%;
}

.header-left {
  display: flex;
  align-items: center;
  gap: 8px;
}

.collapse-btn {
  display: flex;
  align-items: center;
  justify-content: center;
}

/* 内容区 */
.app-content {
  padding: 24px;
  background: var(--bg-body);
  min-height: 0;
}

/* ── 移动端适配 ── */
@media (max-width: 767px) {
  .app-content {
    padding: 12px;
  }

  .app-header {
    padding: 0 12px;
  }
}

@media (min-width: 768px) {
  /* 桌面端：侧边栏不脱出文档流 */
  .sidebar-sider {
    position: relative !important;
  }
}
</style>
