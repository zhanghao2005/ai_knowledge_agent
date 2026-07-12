<script setup lang="ts">
import { ref, onMounted } from "vue";
import {
  NCard,
  NButton,
  NSelect,
  NTag,
  NEmpty,
  NSpin,
  NModal,
  NSpace,
  NPopconfirm,
  useMessage,
} from "naive-ui";
import {
  listUsers,
  updateUserRole,
  updateUserDepartment,
  toggleUserActive,
  listDepartments,
  listUserConversations,
  getConversationDetail,
} from "@/api/admin";
import type { User, Department, ConversationSummary, ConversationDetail } from "@/api/types";

const msg = useMessage();
const users = ref<User[]>([]);
const departments = ref<Department[]>([]);
const loading = ref(false);

// 角色变更弹窗
const showRoleModal = ref(false);
const targetUser = ref<User | null>(null);
const newRole = ref("");
const newDeptIdForRole = ref("");

// 部门变更弹窗
const showDeptModal = ref(false);
const newDeptId = ref("");

// 对话查看弹窗
const showConvModal = ref(false);
const convTargetUsername = ref("");
const convTargetUserId = ref("");
const conversations = ref<ConversationSummary[]>([]);
const convListLoading = ref(false);
const viewingConv = ref<ConversationDetail | null>(null);
const viewingConvLoading = ref(false);

async function load() {
  loading.value = true;
  try {
    users.value = await listUsers();
  } catch (e: unknown) {
    msg.error((e as Error).message || "加载用户列表失败");
  }
  try {
    departments.value = await listDepartments();
    refreshDeptOptions();
  } catch {
    // 部门列表加载失败不影响用户列表展示
    departments.value = [];
    deptOptions.value = [];
  }
  loading.value = false;
}

// ── 角色变更 ──
function openRoleChange(user: User) {
  targetUser.value = user;
  newRole.value = user.role;
  newDeptIdForRole.value = user.department_id || "";
  showRoleModal.value = true;
}

async function submitRole() {
  if (!targetUser.value) return;
  try {
    const result = await updateUserRole(
      targetUser.value.id,
      newRole.value,
      newDeptIdForRole.value || undefined
    );
    if (newDeptIdForRole.value) {
      // 更新本地用户数据中的部门信息
      targetUser.value.department_id = result.department_id;
      targetUser.value.department_name = deptOptions.value.find(
        (d) => d.value === result.department_id
      )?.label || targetUser.value.department_name;
    }
    msg.success("角色已更新");
    showRoleModal.value = false;
    await load();
  } catch (e: unknown) {
    msg.error((e as Error).message || "变更角色失败");
  }
}

const roleOptions = [
  { label: "系统管理员 (admin)", value: "admin" },
  { label: "部门部长 (department_admin)", value: "department_admin" },
  { label: "员工 (editor)", value: "editor" },
  { label: "访客 (viewer)", value: "viewer" },
];

function roleLabel(role: string): string {
  const map: Record<string, string> = {
    admin: "系统管理员",
    department_admin: "部门部长",
    editor: "员工",
    viewer: "访客",
  };
  return map[role] || role;
}

function roleColor(role: string): "error" | "warning" | "info" | "default" {
  const map: Record<string, "error" | "warning" | "info" | "default"> = {
    admin: "error",
    department_admin: "warning",
    editor: "info",
    viewer: "default",
  };
  return map[role] || "default";
}

// ── 部门变更 ──
function openDeptChange(user: User) {
  targetUser.value = user;
  newDeptId.value = user.department_id || "";
  showDeptModal.value = true;
}

async function submitDept() {
  if (!targetUser.value || !newDeptId.value) return;
  try {
    await updateUserDepartment(targetUser.value.id, newDeptId.value);
    msg.success("部门已更新");
    showDeptModal.value = false;
    await load();
  } catch (e: unknown) {
    msg.error((e as Error).message || "变更部门失败");
  }
}

const deptOptions = ref<Array<{ label: string; value: string }>>([]);
function refreshDeptOptions() {
  deptOptions.value = departments.value.map((d) => ({
    label: d.name,
    value: d.id,
  }));
}

// ── 启用/禁用 ──
async function handleToggleActive(user: User) {
  try {
    await toggleUserActive(user.id);
    msg.success(user.is_active ? "已禁用" : "已启用");
    await load();
  } catch (e: unknown) {
    msg.error((e as Error).message || "操作失败");
  }
}

// ── 对话查看 ──
async function openConversations(user: User) {
  convTargetUsername.value = user.username;
  convTargetUserId.value = user.id;
  conversations.value = [];
  viewingConv.value = null;
  showConvModal.value = true;
  convListLoading.value = true;
  try {
    conversations.value = await listUserConversations(user.id);
  } catch (e: unknown) {
    msg.error((e as Error).message || "加载对话列表失败");
  } finally {
    convListLoading.value = false;
  }
}

async function viewConversation(conv: ConversationSummary) {
  viewingConvLoading.value = true;
  try {
    viewingConv.value = await getConversationDetail(conv.id);
  } catch (e: unknown) {
    msg.error((e as Error).message || "加载对话详情失败");
  } finally {
    viewingConvLoading.value = false;
  }
}

function closeConvModal() {
  showConvModal.value = false;
  viewingConv.value = null;
  conversations.value = [];
}

function formatTime(iso: string): string {
  if (!iso) return "";
  const d = new Date(iso);
  return d.toLocaleString("zh-CN", {
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
  });
}

onMounted(async () => {
  await load();
});
</script>

<template>
  <div class="page">
    <h2>用户管理</h2>

    <NSpin :show="loading">
      <NEmpty v-if="!loading && users.length === 0" description="暂无用户" />
      <div v-else class="card-list">
        <NCard v-for="u in users" :key="u.id" size="small">
          <div class="user-row">
            <!-- 左侧：用户信息 -->
            <div class="user-info">
              <strong>{{ u.username }}</strong>
            </div>

            <!-- 中间：标签区 -->
            <div class="user-tags">
              <NTag :type="roleColor(u.role)" size="small">
                {{ roleLabel(u.role) }}
              </NTag>
              <NTag :type="u.is_active ? 'success' : 'default'" size="small">
                {{ u.is_active ? "启用" : "禁用" }}
              </NTag>
              <NTag :type="u.department_id ? 'info' : 'default'" size="small">
                {{ u.department_name || "未分配部门" }}
              </NTag>
            </div>

            <!-- 右侧：操作按钮 -->
            <div class="user-actions">
              <NButton size="tiny" @click="openDeptChange(u)">
                分配部门
              </NButton>
              <NButton size="tiny" @click="openRoleChange(u)">
                变更角色
              </NButton>
              <NPopconfirm @positive-click="() => handleToggleActive(u)">
                <template #trigger>
                  <NButton
                    size="tiny"
                    :type="u.is_active ? 'warning' : 'primary'"
                  >
                    {{ u.is_active ? "禁用" : "启用" }}
                  </NButton>
                </template>
                {{ u.is_active ? "确定禁用该用户？" : "确定启用该用户？" }}
              </NPopconfirm>
              <NButton size="tiny" type="info" @click="openConversations(u)">
                查看对话
              </NButton>
            </div>
          </div>
        </NCard>
      </div>
    </NSpin>

    <!-- 角色变更弹窗 -->
    <NModal v-model:show="showRoleModal">
      <div class="modal-box">
        <h3>变更用户角色</h3>
        <p class="modal-target">用户：{{ targetUser?.username }} ｜ 当前部门：{{ targetUser?.department_name || "无" }}</p>
        <NSelect
          v-model:value="newRole"
          :options="roleOptions"
          placeholder="选择角色"
          style="margin-bottom: 12px"
        />
        <NSelect
          v-model:value="newDeptIdForRole"
          :options="deptOptions"
          placeholder="选择部门（可选，不选则不改变部门）"
          clearable
        />
        <NSpace justify="end" style="margin-top: 20px">
          <NButton @click="showRoleModal = false">取消</NButton>
          <NButton type="primary" @click="submitRole">确认</NButton>
        </NSpace>
      </div>
    </NModal>

    <!-- 部门变更弹窗 -->
    <NModal v-model:show="showDeptModal">
      <div class="modal-box">
        <h3>分配用户部门</h3>
        <p class="modal-target">
          用户：{{ targetUser?.username }} ｜
          当前部门：{{ targetUser?.department_name || "无" }}
        </p>
        <NSelect
          v-model:value="newDeptId"
          :options="deptOptions"
          placeholder="选择部门"
        />
        <NSpace justify="end" style="margin-top: 20px">
          <NButton @click="showDeptModal = false">取消</NButton>
          <NButton type="primary" @click="submitDept">确认</NButton>
        </NSpace>
      </div>
    </NModal>

    <!-- 对话查看弹窗 -->
    <NModal v-model:show="showConvModal" @update:show="closeConvModal">
      <div class="modal-box conv-modal">
        <h3>{{ convTargetUsername }} 的对话记录</h3>

        <div class="conv-layout">
          <!-- 左侧：对话列表 -->
          <div class="conv-list-panel">
            <NSpin :show="convListLoading">
              <NEmpty
                v-if="!convListLoading && conversations.length === 0"
                description="暂无对话"
              />
              <div v-else class="conv-items">
                <div
                  v-for="c in conversations"
                  :key="c.id"
                  class="conv-item"
                  :class="{ active: viewingConv?.id === c.id }"
                  @click="viewConversation(c)"
                >
                  <div class="conv-item-title">
                    {{ c.title || "新对话" }}
                  </div>
                  <div class="conv-item-meta">
                    <span>{{ c.message_count }} 条消息</span>
                    <span>{{ formatTime(c.updated_at) }}</span>
                  </div>
                </div>
              </div>
            </NSpin>
          </div>

          <!-- 右侧：对话详情 -->
          <div class="conv-detail-panel">
            <NSpin :show="viewingConvLoading">
              <NEmpty
                v-if="!viewingConv && !viewingConvLoading"
                description="点击左侧对话查看详情"
              />
              <div v-else-if="viewingConv" class="conv-messages">
                <div
                  v-for="m in viewingConv.messages"
                  :key="m.id"
                  class="conv-msg"
                  :class="'msg-' + m.role"
                >
                  <div class="msg-role">
                    {{ m.role === "user" ? "用户" : "AI" }}
                    <span class="msg-time">{{ formatTime(m.created_at) }}</span>
                  </div>
                  <div class="msg-content">{{ m.content }}</div>
                  <div
                    v-if="m.citations && m.citations.length > 0"
                    class="msg-citations"
                  >
                    <details>
                      <summary>引用 ({{ m.citations.length }})</summary>
                      <div
                        v-for="(cit, idx) in m.citations"
                        :key="idx"
                        class="msg-citation"
                      >
                        <span class="cit-title">{{ cit.document_title }}</span>
                        <span class="cit-score">相关度: {{ (cit.score * 100).toFixed(0) }}%</span>
                        <p class="cit-content">{{ cit.content }}</p>
                      </div>
                    </details>
                  </div>
                </div>
              </div>
            </NSpin>
          </div>
        </div>

        <NSpace justify="end" style="margin-top: 16px">
          <NButton @click="closeConvModal">关闭</NButton>
        </NSpace>
      </div>
    </NModal>
  </div>
</template>

<style scoped>
.page {
  max-width: 900px;
  margin: 0 auto;
}
.page h2 {
  color: var(--text-primary);
  font-size: 22px;
  margin-bottom: 20px;
}
.card-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
}
.card-list :deep(.n-card) {
  border-radius: var(--radius-lg);
  transition: box-shadow var(--transition);
}
.card-list :deep(.n-card:hover) {
  box-shadow: var(--shadow-md);
}
.user-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 10px;
}
.user-info strong {
  color: var(--text-primary);
  font-size: 14px;
}
.user-tags {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-wrap: wrap;
}
.user-actions {
  display: flex;
  align-items: center;
  gap: 6px;
}
.modal-box {
  background: var(--bg-card);
  padding: 28px 32px;
  border-radius: var(--radius-lg);
  width: 460px;
  max-width: 90vw;
  box-shadow: var(--shadow-lg);
}
.modal-box h3 {
  margin-bottom: 12px;
  color: var(--text-primary);
  font-size: 18px;
}
.modal-target {
  margin-bottom: 16px;
  color: var(--text-muted);
  font-size: 13px;
}

/* 对话查看弹窗 */
.conv-modal {
  width: 860px;
  max-height: 80vh;
  display: flex;
  flex-direction: column;
}
.conv-layout {
  display: flex;
  gap: 16px;
  flex: 1;
  min-height: 0;
}
.conv-list-panel {
  width: 240px;
  flex-shrink: 0;
  overflow-y: auto;
  max-height: 55vh;
  border-right: 1px solid var(--border-light);
  padding-right: 12px;
}
.conv-detail-panel {
  flex: 1;
  overflow-y: auto;
  max-height: 55vh;
  min-width: 0;
}
.conv-items {
  display: flex;
  flex-direction: column;
  gap: 6px;
}
.conv-item {
  padding: 10px 12px;
  border-radius: var(--radius-md);
  cursor: pointer;
  transition: background var(--transition);
  border: 1px solid transparent;
}
.conv-item:hover {
  background: var(--bg-hover);
}
.conv-item.active {
  background: var(--bg-hover);
  border-color: var(--primary);
}
.conv-item-title {
  font-size: 13px;
  font-weight: 500;
  color: var(--text-primary);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.conv-item-meta {
  display: flex;
  justify-content: space-between;
  font-size: 11px;
  color: var(--text-muted);
  margin-top: 4px;
}

/* 消息区 */
.conv-messages {
  display: flex;
  flex-direction: column;
  gap: 12px;
}
.conv-msg {
  padding: 10px 14px;
  border-radius: var(--radius-md);
  font-size: 13px;
  line-height: 1.6;
}
.msg-user {
  background: var(--bg-hover);
  align-self: flex-end;
}
.msg-assistant {
  background: #f0faf4;
  border: 1px solid #d0f0dd;
}
.msg-role {
  font-size: 11px;
  font-weight: 600;
  color: var(--text-muted);
  margin-bottom: 4px;
}
.msg-time {
  font-weight: 400;
  margin-left: 8px;
  color: var(--text-muted);
}
.msg-content {
  white-space: pre-wrap;
  word-break: break-word;
  color: var(--text-primary);
}
.msg-citations {
  margin-top: 8px;
  font-size: 12px;
}
.msg-citations summary {
  cursor: pointer;
  color: var(--text-muted);
}
.msg-citation {
  margin-top: 6px;
  padding: 6px 8px;
  background: rgba(0,0,0,0.03);
  border-radius: 4px;
  font-size: 11px;
}
.cit-title {
  font-weight: 600;
  color: var(--primary);
}
.cit-score {
  margin-left: 8px;
  color: var(--text-muted);
}
.cit-content {
  margin: 4px 0 0;
  color: var(--text-muted);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

@media (max-width: 767px) {
  .page { padding: 0; }
  .page h2 { font-size: 18px; }
  .user-row { flex-direction: column; align-items: flex-start; gap: 8px; }
  .user-left { flex-wrap: wrap; }
  .tab-bar { overflow-x: auto; }
  .modal-box { padding: 20px 16px; }
}
</style>
