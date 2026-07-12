<script setup lang="ts">
import { ref, onMounted } from "vue";
import {
  NCard,
  NButton,
  NModal,
  NForm,
  NFormItem,
  NInput,
  NSelect,
  NSwitch,
  NSpace,
  NTag,
  NEmpty,
  NSpin,
  useMessage,
} from "naive-ui";
import {
  listAgents,
  createAgent,
  updateAgent,
  deleteAgent,
} from "@/api/agents";
import type { AgentConfig } from "@/api/types";

const msg = useMessage();

const agents = ref<AgentConfig[]>([]);
const loading = ref(false);

const showModal = ref(false);
const editingAgent = ref<AgentConfig | null>(null);
const form = ref({
  name: "",
  agent_type: "chat",
  model: "qwen3.7-max",
  system_prompt: "",
  tools_text: "",
  is_active: true,
});
const submitting = ref(false);

async function load() {
  loading.value = true;
  try { agents.value = await listAgents(); }
  catch { msg.error("加载失败"); }
  finally { loading.value = false; }
}

function openCreate() {
  editingAgent.value = null;
  form.value = { name: "", agent_type: "chat", model: "qwen3.7-max", system_prompt: "", tools_text: "", is_active: true };
  showModal.value = true;
}

function openEdit(a: AgentConfig) {
  editingAgent.value = a;
  form.value = {
    name: a.name,
    agent_type: a.agent_type,
    model: a.model,
    system_prompt: a.system_prompt || "",
    tools_text: Array.isArray(a.tools) ? a.tools.join("\n") : "",
    is_active: a.is_active,
  };
  showModal.value = true;
}

async function submit() {
  submitting.value = true;
  const data = {
    name: form.value.name,
    agent_type: form.value.agent_type,
    model: form.value.model,
    system_prompt: form.value.system_prompt || null,
    tools: form.value.tools_text.split("\n").map(t => t.trim()).filter(Boolean),
    is_active: form.value.is_active,
  };
  try {
    if (editingAgent.value) {
      await updateAgent(editingAgent.value.id, data);
      msg.success("已更新");
    } else {
      await createAgent(data);
      msg.success("已创建");
    }
    showModal.value = false;
    await load();
  } catch (e: unknown) { msg.error((e as Error).message); }
  finally { submitting.value = false; }
}

async function remove(id: string) {
  try { await deleteAgent(id); msg.success("已删除"); await load(); }
  catch (e: unknown) { msg.error((e as Error).message); }
}

onMounted(load);
</script>

<template>
  <div class="page">
    <div class="toolbar">
      <h2>Agent 管理</h2>
      <NButton type="primary" @click="openCreate">新建 Agent</NButton>
    </div>

    <NSpin :show="loading">
      <NEmpty v-if="!loading && agents.length === 0" description="暂无 Agent" />
      <div v-else class="card-grid">
        <NCard v-for="a in agents" :key="a.id" size="small" class="agent-card">
          <div class="agent-body">
            <div>
              <div class="agent-head">
                <strong>{{ a.name }}</strong>
                <NSwitch v-model:value="a.is_active" size="small" @update:value="(v: boolean) => { a.is_active = v; updateAgent(a.id, { is_active: v }).catch(() => { a.is_active = !v }); }" />
              </div>
              <div class="agent-meta">
                <NTag size="small">{{ a.agent_type }}</NTag>
                <NTag size="small" type="info">{{ a.model }}</NTag>
                <span class="agent-date">{{ new Date(a.created_at).toLocaleDateString("zh-CN") }}</span>
              </div>
              <p v-if="a.system_prompt" class="agent-prompt">{{ a.system_prompt.slice(0, 120) }}{{ a.system_prompt.length > 120 ? "..." : "" }}</p>
            </div>
            <NSpace>
              <NButton size="small" @click="openEdit(a)">编辑</NButton>
              <NButton size="small" type="error" @click="remove(a.id)">删除</NButton>
            </NSpace>
          </div>
        </NCard>
      </div>
    </NSpin>

    <NModal v-model:show="showModal" :mask-closable="false">
      <div class="modal-box">
        <h3>{{ editingAgent ? "编辑 Agent" : "新建 Agent" }}</h3>
        <NForm>
          <NFormItem label="名称" required>
            <NInput v-model:value="form.name" placeholder="Agent 名称" />
          </NFormItem>
          <NFormItem label="类型">
            <NSelect v-model:value="form.agent_type" :options="[
              { label: 'retrieval — 知识检索', value: 'retrieval' },
              { label: 'chat — 对话聊天', value: 'chat' },
              { label: 'workflow — 工作流', value: 'workflow' },
            ]" />
          </NFormItem>
          <NFormItem label="模型">
            <NInput v-model:value="form.model" />
          </NFormItem>
          <NFormItem label="系统提示词">
            <NInput v-model:value="form.system_prompt" type="textarea" :rows="3" placeholder="定义 Agent 的行为角色" />
          </NFormItem>
          <NFormItem label="工具列表（一行一个）">
            <NInput v-model:value="form.tools_text" type="textarea" :rows="2" placeholder="search_knowledge" />
          </NFormItem>
          <NFormItem label="激活">
            <NSwitch v-model:value="form.is_active" />
          </NFormItem>
        </NForm>
        <NSpace justify="end">
          <NButton @click="showModal = false">取消</NButton>
          <NButton type="primary" :loading="submitting" @click="submit">保存</NButton>
        </NSpace>
      </div>
    </NModal>
  </div>
</template>

<style scoped>
.page { max-width: 1100px; margin: 0 auto; }
.toolbar { display: flex; justify-content: space-between; align-items: center; margin-bottom: 24px; }
.toolbar h2 { color: var(--text-primary); font-size: 22px; }
.card-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(340px, 1fr)); gap: 14px; }
.agent-card { border-radius: var(--radius-lg); transition: transform var(--transition), box-shadow var(--transition); }
.agent-card:hover { transform: translateY(-2px); box-shadow: var(--shadow-md); }
.agent-body { display: flex; flex-direction: column; justify-content: space-between; min-height: 120px; gap: 10px; }
.agent-head { display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px; }
.agent-head strong { color: var(--text-primary); }
.agent-meta { display: flex; align-items: center; gap: 6px; }
.agent-date { font-size: 12px; color: var(--text-muted); }
.agent-prompt { font-size: 12px; color: var(--text-secondary); margin-top: 6px; line-height: 1.5; }
.modal-box { background: var(--bg-card); padding: 28px 32px; border-radius: var(--radius-lg); width: 520px; max-width: 90vw; box-shadow: var(--shadow-lg); }
.modal-box h3 { margin-bottom: 20px; color: var(--text-primary); font-size: 18px; }

@media (max-width: 767px) {
  .toolbar {
    flex-direction: column;
    align-items: flex-start;
    gap: 12px;
  }
  .toolbar h2 { font-size: 18px; }
  .card-grid { grid-template-columns: 1fr; }
  .modal-box { padding: 20px 16px; }
}
</style>
