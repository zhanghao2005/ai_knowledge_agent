<script setup lang="ts">
import { ref, computed, onMounted, watch, h } from "vue";
import { useRoute, useRouter } from "vue-router";
import {
  NCard,
  NButton,
  NModal,
  NForm,
  NFormItem,
  NInput,
  NInputNumber,
  NSelect,
  NTag,
  NEmpty,
  NSpin,
  NSpace,
  NIcon,
  NDropdown,
  useMessage,
} from "naive-ui";
import {
  CloudUploadOutline,
  DocumentTextOutline,
  TrashOutline,
  SettingsOutline,
} from "@vicons/ionicons5";
import { useAuthStore } from "@/stores/auth";
import {
  listKnowledgeBases,
  createKnowledgeBase,
  updateKnowledgeBase,
  deleteKnowledgeBase,
} from "@/api/knowledgeBases";
import {
  listDocuments,
  uploadDocument,
  deleteDocument,
} from "@/api/documents";
import type { KnowledgeBase, Document } from "@/api/types";

const route = useRoute();
const router = useRouter();
const auth = useAuthStore();
const msg = useMessage();

// ===== 知识库 =====
const kbs = ref<KnowledgeBase[]>([]);
const kbsLoading = ref(false);
const creatingDefault = ref(false);

// ===== 选中的知识库 =====
const selectedKbId = ref<string>("");
const selectedKb = computed(() =>
  kbs.value.find((k) => k.id === selectedKbId.value) || null
);

// ===== 文档 =====
const docs = ref<Document[]>([]);
const docsLoading = ref(false);

// ===== KB 弹窗 =====
const showKbModal = ref(false);
const editingKB = ref<KnowledgeBase | null>(null);
const kbForm = ref({
  name: "",
  description: "",
  embedding_model: "text-embedding-3-small",
  chunk_size: 1000,
  chunk_overlap: 200,
});
const kbSubmitting = ref(false);

// ===== 加载知识库列表 =====
async function loadKBs() {
  kbsLoading.value = true;
  try {
    kbs.value = await listKnowledgeBases();
  } catch (e: unknown) {
    msg.error((e as Error).message || "加载知识库失败");
  } finally {
    kbsLoading.value = false;
  }
}

// ===== 自动创建默认知识库 =====
async function ensureDefaultKB() {
  if (kbs.value.length > 0) return;
  creatingDefault.value = true;
  try {
    await createKnowledgeBase({
      name: "我的文档",
      description: "默认知识库，用于存放您上传的文档",
      embedding_model: "text-embedding-3-small",
      chunk_size: 1000,
      chunk_overlap: 200,
    });
    await loadKBs();
  } catch (e: unknown) {
    msg.error((e as Error).message || "自动创建知识库失败");
  } finally {
    creatingDefault.value = false;
  }
}

// ===== KB 下拉选项 =====
const kbOptions = computed(() =>
  kbs.value.map((k) => ({ label: k.name, value: k.id }))
);

function onKbSelect(id: string) {
  selectedKbId.value = id;
  router.replace({ query: { kb_id: id } });
}

// ===== Admin KB 管理菜单 =====
const kbMenuOptions = computed(() => [
  {
    label: "编辑",
    key: "edit",
    icon: () => h(NIcon, null, { default: () => h(SettingsOutline) }),
  },
  {
    label: "删除",
    key: "delete",
  },
]);

function handleKbMenu(key: string) {
  if (key === "edit" && selectedKb.value) {
    openEditKB(selectedKb.value);
  } else if (key === "delete") {
    removeKB(selectedKbId.value);
  }
}

// ===== 加载文档 =====
async function loadDocs() {
  if (!selectedKbId.value) return;
  docsLoading.value = true;
  try {
    docs.value = await listDocuments(selectedKbId.value);
  } catch (e: unknown) {
    msg.error((e as Error).message || "加载文档列表失败");
  } finally {
    docsLoading.value = false;
  }
}

watch(selectedKbId, () => {
  if (selectedKbId.value) loadDocs();
});

// ===== KB CRUD (admin) =====
function openCreateKB() {
  editingKB.value = null;
  kbForm.value = {
    name: "",
    description: "",
    embedding_model: "text-embedding-3-small",
    chunk_size: 1000,
    chunk_overlap: 200,
  };
  showKbModal.value = true;
}

function openEditKB(kb: KnowledgeBase) {
  editingKB.value = kb;
  kbForm.value = {
    name: kb.name,
    description: kb.description || "",
    embedding_model: kb.embedding_model,
    chunk_size: kb.chunk_size,
    chunk_overlap: kb.chunk_overlap,
  };
  showKbModal.value = true;
}

async function submitKB() {
  kbSubmitting.value = true;
  try {
    if (editingKB.value) {
      await updateKnowledgeBase(editingKB.value.id, kbForm.value);
      msg.success("知识库已更新");
    } else {
      await createKnowledgeBase(kbForm.value);
      msg.success("知识库已创建");
    }
    showKbModal.value = false;
    await loadKBs();
    if (!editingKB.value && kbs.value.length > 0) {
      selectedKbId.value = kbs.value[kbs.value.length - 1].id;
    }
  } catch (e: unknown) {
    msg.error((e as Error).message || "操作失败");
  } finally {
    kbSubmitting.value = false;
  }
}

async function removeKB(id: string) {
  try {
    await deleteKnowledgeBase(id);
    msg.success("知识库已删除");
    if (selectedKbId.value === id) {
      selectedKbId.value = "";
      docs.value = [];
    }
    await loadKBs();
  } catch (e: unknown) {
    msg.error((e as Error).message || "删除失败");
  }
}

// ===== 文档操作 =====
const uploading = ref(false);
const dropRef = ref<HTMLElement | null>(null);

function triggerFileInput() {
  const input = document.createElement("input");
  input.type = "file";
  input.accept = ".pdf,.txt,.md,.docx,.csv,.html";
  input.multiple = true;
  input.onchange = () => {
    const files = input.files;
    if (files) {
      for (let i = 0; i < files.length; i++) {
        uploadFile(files[i]);
      }
    }
  };
  input.click();
}

async function uploadFile(file: File) {
  if (!selectedKbId.value) {
    msg.error("请先选择知识库");
    return;
  }
  uploading.value = true;
  try {
    await uploadDocument(selectedKbId.value, file);
    msg.success(`${file.name} 上传成功`);
    await loadDocs();
  } catch (e: unknown) {
    msg.error((e as Error).message || "上传失败");
  } finally {
    uploading.value = false;
  }
}

function onDrop(e: DragEvent) {
  e.preventDefault();
  const files = e.dataTransfer?.files;
  if (files) {
    for (let i = 0; i < files.length; i++) {
      uploadFile(files[i]);
    }
  }
}
function onDragOver(e: DragEvent) {
  e.preventDefault();
}

async function removeDoc(id: string) {
  try {
    await deleteDocument(id);
    msg.success("文档已删除");
    await loadDocs();
  } catch (e: unknown) {
    msg.error((e as Error).message || "删除失败");
  }
}

// ===== 文档状态 =====
type TagType = "default" | "error" | "warning" | "success" | "primary" | "info";
function statusColor(status: string): TagType {
  const map: Record<string, TagType> = {
    uploaded: "info",
    processing: "warning",
    completed: "success",
    error: "error",
  };
  return map[status] || "default";
}
function statusLabel(status: string): string {
  const map: Record<string, string> = {
    uploaded: "已上传",
    processing: "处理中",
    completed: "已完成",
    error: "失败",
  };
  return map[status] || status;
}

function formatDate(d: string): string {
  const date = new Date(d);
  const now = new Date();
  const diff = now.getTime() - date.getTime();
  if (diff < 60000) return "刚刚";
  if (diff < 3600000) return `${Math.floor(diff / 60000)} 分钟前`;
  if (diff < 86400000) return `${Math.floor(diff / 3600000)} 小时前`;
  return date.toLocaleDateString("zh-CN");
}

function formatSize(bytes: number | undefined): string {
  if (!bytes) return "";
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1048576) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / 1048576).toFixed(1)} MB`;
}

// ===== 初始化 =====
onMounted(async () => {
  await loadKBs();
  await ensureDefaultKB();

  const preset = route.query.kb_id as string;
  if (preset && kbs.value.some((k) => k.id === preset)) {
    selectedKbId.value = preset;
  } else if (kbs.value.length > 0) {
    selectedKbId.value = kbs.value[0].id;
  }
});
</script>

<template>
  <div class="knowledge-page">
    <!-- 页头 -->
    <div class="page-header">
      <h2>知识库</h2>
      <div class="page-header-right">
        <NSelect
          v-if="kbs.length > 1"
          :value="selectedKbId"
          :options="kbOptions"
          :consistent-menu-width="false"
          style="width: 180px"
          @update:value="onKbSelect"
        />
        <NButton v-if="auth.isAdmin" type="primary" size="small" @click="openCreateKB">
          新建
        </NButton>
        <NDropdown
          v-if="auth.isAdmin && selectedKb"
          trigger="click"
          :options="kbMenuOptions"
          @select="handleKbMenu"
        >
          <NButton size="small">
            <template #icon>
              <NIcon><SettingsOutline /></NIcon>
            </template>
          </NButton>
        </NDropdown>
      </div>
    </div>

    <NSpin :show="kbsLoading || creatingDefault">
      <template v-if="selectedKb">
        <!-- 上传区 -->
        <div
          ref="dropRef"
          class="upload-zone"
          :class="{ 'is-uploading': uploading }"
          @click="triggerFileInput"
          @drop="onDrop"
          @dragover="onDragOver"
        >
          <NIcon :size="40" color="#7EC8A3">
            <CloudUploadOutline />
          </NIcon>
          <p class="upload-title">
            {{ uploading ? "上传中..." : "点击或拖拽文件到此处上传" }}
          </p>
          <p class="upload-hint">支持 PDF、TXT、Markdown、Word、CSV，可多选/批量拖拽</p>
        </div>

        <!-- 文档列表 -->
        <div class="doc-section">
          <div class="doc-section-header">
            <h3>文档列表</h3>
            <span class="doc-count">共 {{ docs.length }} 个文档</span>
          </div>

          <NSpin :show="docsLoading">
            <NEmpty
              v-if="!docsLoading && docs.length === 0"
              description="暂无文档，上传文档开始构建知识库"
            />

            <div v-else class="doc-list">
              <NCard
                v-for="doc in docs"
                :key="doc.id"
                size="small"
                class="doc-card"
              >
                <div class="doc-row">
                  <div class="doc-icon">
                    <NIcon :size="22" color="#7EC8A3">
                      <DocumentTextOutline />
                    </NIcon>
                  </div>
                  <div class="doc-main">
                    <strong class="doc-title">{{ doc.title }}</strong>
                    <div class="doc-meta">
                      <NTag :type="statusColor(doc.status)" size="small">
                        {{ statusLabel(doc.status) }}
                      </NTag>
                      <span class="meta-divider">|</span>
                      <span>{{ doc.file_type.toUpperCase() }}</span>
                      <span class="meta-divider">|</span>
                      <span>{{ doc.chunk_count }} 分块</span>
                      <span class="meta-divider">|</span>
                      <span>{{ formatDate(doc.created_at) }}</span>
                    </div>
                  </div>
                  <NButton
                    size="small"
                    type="error"
                    @click="removeDoc(doc.id)"
                  >
                    <template #icon>
                      <NIcon><TrashOutline /></NIcon>
                    </template>
                    删除
                  </NButton>
                </div>
              </NCard>
            </div>
          </NSpin>
        </div>
      </template>

      <!-- 兜底：无知识库 -->
      <NEmpty
        v-if="!kbsLoading && !creatingDefault && kbs.length === 0"
        description="知识库加载失败"
        style="margin-top: 64px"
      >
        <template #extra>
          <NButton type="primary" @click="loadKBs().then(ensureDefaultKB)">
            重新加载
          </NButton>
        </template>
      </NEmpty>
    </NSpin>

    <!-- KB 新建/编辑弹窗 -->
    <NModal v-model:show="showKbModal" :mask-closable="false">
      <div class="modal-box">
        <h3>{{ editingKB ? "编辑知识库" : "新建知识库" }}</h3>
        <NForm>
          <NFormItem label="名称" required>
            <NInput v-model:value="kbForm.name" placeholder="知识库名称" />
          </NFormItem>
          <NFormItem label="描述">
            <NInput
              v-model:value="kbForm.description"
              type="textarea"
              :rows="2"
              placeholder="可选描述"
            />
          </NFormItem>
          <NFormItem label="向量化模型">
            <NInput v-model:value="kbForm.embedding_model" />
          </NFormItem>
          <NFormItem label="分块大小">
            <NInputNumber
              v-model:value="kbForm.chunk_size"
              :min="100"
              :max="8000"
            />
          </NFormItem>
          <NFormItem label="分块重叠">
            <NInputNumber
              v-model:value="kbForm.chunk_overlap"
              :min="0"
              :max="1000"
            />
          </NFormItem>
        </NForm>
        <NSpace justify="end" style="margin-top: 8px">
          <NButton @click="showKbModal = false">取消</NButton>
          <NButton type="primary" :loading="kbSubmitting" @click="submitKB">
            保存
          </NButton>
        </NSpace>
      </div>
    </NModal>
  </div>
</template>

<style scoped>
.knowledge-page {
  max-width: 1100px;
  margin: 0 auto;
}

/* 页头 */
.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
}
.page-header h2 {
  color: var(--text-primary);
  font-size: 22px;
  font-weight: 700;
}
.page-header-right {
  display: flex;
  align-items: center;
  gap: 8px;
}

/* 上传区 */
.upload-zone {
  margin-bottom: 24px;
  padding: 32px 20px;
  border: 2px dashed var(--border);
  border-radius: var(--radius-lg);
  background: var(--bg-card);
  cursor: pointer;
  transition: border-color var(--transition), background var(--transition);
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 10px;
}
.upload-zone:hover {
  border-color: #7EC8A3;
  background: rgba(126, 200, 163, 0.03);
}
.upload-zone.is-uploading {
  pointer-events: none;
  opacity: 0.6;
}
.upload-title {
  font-size: 15px;
  color: var(--text-primary);
  margin: 0;
}
.upload-hint {
  font-size: 12px;
  color: var(--text-muted);
  margin: 0;
}

/* 文档区 */
.doc-section {
  margin-top: 4px;
}
.doc-section-header {
  display: flex;
  align-items: baseline;
  gap: 12px;
  margin-bottom: 14px;
}
.doc-section-header h3 {
  font-size: 16px;
  color: var(--text-primary);
  font-weight: 600;
}
.doc-count {
  font-size: 13px;
  color: var(--text-muted);
}
.doc-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.doc-card {
  border-radius: var(--radius-lg);
  transition: box-shadow var(--transition);
}
.doc-card:hover {
  box-shadow: var(--shadow-md);
}
.doc-row {
  display: flex;
  align-items: center;
  gap: 14px;
}
.doc-icon {
  flex-shrink: 0;
  width: 36px;
  height: 36px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: var(--primary-light);
  border-radius: var(--radius-sm);
}
.doc-main {
  min-width: 0;
  flex: 1;
}
.doc-title {
  color: var(--text-primary);
  font-size: 14px;
  display: block;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.doc-meta {
  display: flex;
  align-items: center;
  gap: 6px;
  margin-top: 5px;
  font-size: 12px;
  color: var(--text-muted);
  flex-wrap: wrap;
}
.meta-divider {
  color: var(--border);
}

/* Modal */
.modal-box {
  background: var(--bg-card);
  padding: 28px 32px;
  border-radius: var(--radius-lg);
  width: 520px;
  max-width: 90vw;
  box-shadow: var(--shadow-lg);
}
.modal-box h3 {
  margin-bottom: 20px;
  color: var(--text-primary);
  font-size: 18px;
}

/* ── 移动端适配 ── */
@media (max-width: 767px) {
  .knowledge-page {
    padding: 0;
  }
  .page-header {
    flex-direction: column;
    align-items: flex-start;
    gap: 12px;
  }
  .page-header h2 {
    font-size: 18px;
  }
  .page-header-right {
    width: 100%;
    flex-wrap: wrap;
  }
  .stats-row {
    grid-template-columns: 1fr 1fr;
  }
  .tab-bar {
    overflow-x: auto;
  }
  .doc-row {
    flex-wrap: wrap;
  }
  .modal-box {
    padding: 20px 16px;
  }
}
</style>
