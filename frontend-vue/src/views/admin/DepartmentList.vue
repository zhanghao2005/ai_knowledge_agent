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
  NSpace,
  NEmpty,
  NSpin,
  useMessage,
} from "naive-ui";
import { listDepartments, createDepartment } from "@/api/admin";
import type { Department } from "@/api/types";

const msg = useMessage();
const departments = ref<Department[]>([]);
const loading = ref(false);

const showModal = ref(false);
const form = ref({ name: "", parent_id: "" });
const submitting = ref(false);

async function loadDepartments() {
  loading.value = true;
  try { departments.value = await listDepartments(); }
  catch { msg.error("加载失败"); }
  finally { loading.value = false; }
}

function openCreate() {
  form.value = { name: "", parent_id: "" };
  showModal.value = true;
}

async function submit() {
  submitting.value = true;
  try {
    await createDepartment(form.value.name, form.value.parent_id || undefined);
    msg.success("部门已创建");
    showModal.value = false;
    await loadDepartments();
  } catch (e: unknown) { msg.error((e as Error).message); }
  finally { submitting.value = false; }
}

onMounted(loadDepartments);
</script>

<template>
  <div class="page">
    <div class="toolbar">
      <h2>部门管理</h2>
      <NButton type="primary" @click="openCreate">
        新建部门
      </NButton>
    </div>

    <NSpin :show="loading">
      <NEmpty v-if="!loading && departments.length === 0" description="暂无部门" />
      <div v-else class="card-list">
        <NCard v-for="d in departments" :key="d.id" size="small">
          <div class="row">
            <strong>{{ d.name }}</strong>
            <span style="font-size: 12px; color: var(--n-text-color-3)">
              {{ d.parent_id ? "子部门" : "顶级部门" }}
            </span>
          </div>
        </NCard>
      </div>
    </NSpin>

    <NModal v-model:show="showModal">
      <div class="modal-box">
        <h3>新建部门</h3>
        <NForm>
          <NFormItem label="部门名称" required>
            <NInput v-model:value="form.name" placeholder="部门名称" />
          </NFormItem>
          <NFormItem label="上级部门">
            <NSelect
              v-model:value="form.parent_id"
              :options="departments.map(d => ({ label: d.name, value: d.id }))"
              placeholder="无（顶级部门）"
              clearable
            />
          </NFormItem>
        </NForm>
        <NSpace justify="end">
          <NButton @click="showModal = false">取消</NButton>
          <NButton type="primary" :loading="submitting" @click="submit">创建</NButton>
        </NSpace>
      </div>
    </NModal>
  </div>
</template>

<style scoped>
.page { max-width: 800px; margin: 0 auto; }
.toolbar { display: flex; justify-content: space-between; align-items: center; margin-bottom: 24px; flex-wrap: wrap; gap: 12px; }
.toolbar h2 { color: var(--text-primary); font-size: 22px; }
.card-list { display: flex; flex-direction: column; gap: 10px; }
.card-list :deep(.n-card) { border-radius: var(--radius-lg); transition: box-shadow var(--transition); }
.card-list :deep(.n-card:hover) { box-shadow: var(--shadow-md); }
.row { display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 8px; }
.row strong { color: var(--text-primary); }
.modal-box { background: var(--bg-card); padding: 28px 32px; border-radius: var(--radius-lg); width: 420px; max-width: 90vw; box-shadow: var(--shadow-lg); }
.modal-box h3 { margin-bottom: 20px; color: var(--text-primary); font-size: 18px; }

@media (max-width: 767px) {
  .toolbar h2 { font-size: 18px; }
  .modal-box { padding: 20px 16px; }
}
</style>
