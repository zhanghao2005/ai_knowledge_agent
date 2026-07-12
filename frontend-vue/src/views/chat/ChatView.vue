<script setup lang="ts">
import { ref, onMounted, nextTick, watch } from "vue";
import { useRoute } from "vue-router";
import {
  NLayout,
  NLayoutSider,
  NLayoutContent,
  NLayoutHeader,
  NButton,
  NInput,
  NSelect,
  NSpace,
  NIcon,
  NTag,
  NSpin,
  NEmpty,
  useMessage,
} from "naive-ui";
import { AddOutline, TrashOutline } from "@vicons/ionicons5";
import MarkdownRenderer from "@/components/MarkdownRenderer.vue";
import {
  listConversations,
  createConversation,
  getConversation,
  deleteConversation,
  chatStream,
} from "@/api/conversations";
import { listKnowledgeBases } from "@/api/knowledgeBases";
import type { Conversation, ChatMessage, KnowledgeBase } from "@/api/types";

const route = useRoute();
const message = useMessage();

// 对话列表
const conversations = ref<Conversation[]>([]);
const currentConvId = ref<string | null>(null);
const loading = ref(false);

// 消息
const messages = ref<ChatMessage[]>([]);
const inputText = ref("");
const isStreaming = ref(false);
const abortController = ref<AbortController | null>(null);
const messagesEl = ref<HTMLElement | null>(null);

// 当前对话标题
const currentTitle = ref("");

// 知识库选择
const kbs = ref<KnowledgeBase[]>([]);
const selectedKbIds = ref<string[]>([]);

// 加载对话列表
async function loadConversations() {
  try {
    conversations.value = await listConversations();
  } catch (e) {
    console.error(e);
  }
}

// 选中对话
async function selectConversation(id: string) {
  currentConvId.value = id;
  try {
    const conv = await getConversation(id);
    messages.value = conv.messages || [];
    currentTitle.value = conv.title || "新对话";
    scrollToBottom();
  } catch (e) {
    message.error("加载对话失败");
  }
}

// 新建对话
async function newConversation() {
  try {
    const conv = await createConversation();
    conversations.value.unshift(conv);
    currentConvId.value = conv.id;
    messages.value = [];
    currentTitle.value = "新对话";
  } catch (e) {
    message.error("创建对话失败");
  }
}

// 删除对话
async function removeConversation(id: string) {
  try {
    await deleteConversation(id);
    conversations.value = conversations.value.filter((c) => c.id !== id);
    if (currentConvId.value === id) {
      currentConvId.value = null;
      messages.value = [];
      currentTitle.value = "";
    }
    message.success("已删除");
  } catch (e) {
    message.error("删除失败");
  }
}

// 发送消息 (SSE 流式)
async function sendMessage() {
  const text = inputText.value.trim();
  if (!text || isStreaming.value) return;
  if (!currentConvId.value) await newConversation();
  if (!currentConvId.value) return;

  inputText.value = "";
  messages.value.push({ role: "user", content: text });
  messages.value.push({ role: "assistant", content: "" });
  scrollToBottom();

  const lastIdx = messages.value.length - 1;
  isStreaming.value = true;
  abortController.value = new AbortController();

  try {
    const reader = await chatStream(
      currentConvId.value,
      text,
      selectedKbIds.value.length > 0 ? selectedKbIds.value : undefined,
      abortController.value.signal
    );
    const decoder = new TextDecoder();
    let buffer = "";

    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });
      const lines = buffer.split("\n");
      buffer = lines.pop() || "";
      for (const line of lines) {
        if (!line.startsWith("data: ")) continue;
        const data = JSON.parse(line.slice(6));
        if (data.type === "chunk") {
          messages.value[lastIdx].content += data.content;
          scrollToBottom();
        } else if (data.type === "done") {
          messages.value[lastIdx].citations = data.citations || [];
        } else if (data.type === "error") {
          messages.value[lastIdx].content += `\n\n[出错了: ${data.message}]`;
        }
      }
    }
  } catch (e: unknown) {
    if ((e as Error).name === "AbortError") {
      messages.value[lastIdx].content += "\n\n[已停止生成]";
    } else {
      messages.value[lastIdx].content += `\n\n[出错了: ${(e as Error).message}]`;
    }
  } finally {
    isStreaming.value = false;
    abortController.value = null;
  }
}

function stopGeneration() {
  abortController.value?.abort();
}

function scrollToBottom() {
  nextTick(() => {
    if (messagesEl.value) {
      messagesEl.value.scrollTop = messagesEl.value.scrollHeight;
    }
  });
}

// 加载知识库列表
async function loadKBs() {
  try {
    kbs.value = await listKnowledgeBases();
  } catch {
    /* empty */
  }
}

// URL 参数指定对话
onMounted(async () => {
  await Promise.all([loadConversations(), loadKBs()]);
  const convId = route.params.conversationId as string;
  if (convId) {
    await selectConversation(convId);
  }
});

watch(() => route.params.conversationId, (id) => {
  if (id && id !== currentConvId.value) selectConversation(id as string);
});
</script>

<template>
  <div style="height: calc(100vh - 120px); display: flex">
    <!-- 左侧对话列表 -->
    <div class="chat-sidebar">
      <NButton
        type="primary"
        block
        @click="newConversation"
        style="margin-bottom: 12px; border-radius: 8px"
      >
        <NIcon><AddOutline /></NIcon>
        新建对话
      </NButton>

      <div class="conv-list">
        <div
          v-for="conv in conversations"
          :key="conv.id"
          class="conv-item"
          :class="{ active: conv.id === currentConvId }"
          @click="selectConversation(conv.id)"
        >
          <span class="conv-title">{{ conv.title || "新对话" }}</span>
          <NButton
            text
            size="tiny"
            @click.stop="removeConversation(conv.id)"
            class="conv-delete"
          >
            <NIcon><TrashOutline /></NIcon>
          </NButton>
        </div>
        <NEmpty v-if="conversations.length === 0" description="暂无对话" size="small" />
      </div>
    </div>

    <!-- 主聊天区 -->
    <div class="chat-main">
      <div class="chat-header">
        <span class="chat-header-title">{{ currentTitle || "选择或新建一个对话" }}</span>
        <NSelect
          v-model:value="selectedKbIds"
          :options="kbs.map(k => ({ label: k.name, value: k.id }))"
          multiple
          placeholder="选择知识库（空=全部）"
          clearable
          :consistent-menu-width="false"
          class="kb-select"
        />
      </div>

      <div class="chat-messages" ref="messagesEl">
        <div v-if="messages.length === 0" class="chat-welcome">
          <h2>有什么可以帮助您的？</h2>
          <p>在下方输入问题，AI 将基于知识库文档为您解答。</p>
        </div>

        <div
          v-for="(msg, idx) in messages"
          :key="idx"
          class="message"
          :class="msg.role"
        >
          <div class="message-bubble">
            <div
              v-if="msg.role === 'user'"
              v-text="msg.content"
            ></div>
            <div v-else>
              <MarkdownRenderer
                v-if="msg.content"
                :content="msg.content"
              />
              <span v-else class="thinking-text">思考中...</span>
            </div>
            <!-- 引用 -->
            <details
              v-if="msg.citations && msg.citations.length > 0"
              class="citations"
            >
              <summary>引用 {{ msg.citations.length }} 篇文档</summary>
              <div
                v-for="c in msg.citations"
                :key="c.chunk_id"
                class="citation-item"
              >
                <div class="citation-title">
                  {{ c.document_title }}
                  <span class="citation-score">相关度: {{ c.score.toFixed(2) }}</span>
                </div>
                <div class="citation-content">{{ c.content.slice(0, 200) }}</div>
              </div>
            </details>
          </div>
        </div>
      </div>

      <!-- 输入区 -->
      <div class="chat-input-area">
        <div class="input-row">
          <input
            v-model="inputText"
            type="text"
            placeholder="输入您的问题，按 Enter 发送..."
            :disabled="isStreaming"
            @keyup.enter="sendMessage"
            class="chat-input"
          />
          <NButton
            v-if="!isStreaming"
            type="primary"
            @click="sendMessage"
            :disabled="!inputText.trim()"
            style="border-radius: 8px"
          >
            发送
          </NButton>
          <NButton
            v-else
            type="warning"
            @click="stopGeneration"
            style="border-radius: 8px"
          >
            停止
          </NButton>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.chat-sidebar {
  width: 260px;
  flex-shrink: 0;
  padding: 12px;
  border-right: 1px solid var(--border-light);
  display: flex;
  flex-direction: column;
  background: var(--bg-sidebar);
  border-radius: var(--radius-lg) 0 0 var(--radius-lg);
}
.conv-list {
  flex: 1;
  overflow-y: auto;
}
.conv-item {
  padding: 10px 12px;
  border-radius: var(--radius-sm);
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 2px;
  font-size: 13px;
  transition: background var(--transition);
}
.conv-item:hover { background: rgba(126, 200, 163, 0.08); }
.conv-item.active { background: rgba(126, 200, 163, 0.15); font-weight: 600; color: var(--text-primary); }
.conv-title {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  flex: 1;
  color: var(--text-secondary);
}
.conv-item.active .conv-title { color: var(--text-primary); }
.conv-delete { opacity: 0; transition: opacity var(--transition); }
.conv-item:hover .conv-delete { opacity: 1; }

.chat-main {
  flex: 1;
  display: flex;
  flex-direction: column;
  min-width: 0;
  background: var(--bg-card);
  border-radius: 0 var(--radius-lg) var(--radius-lg) 0;
}
.chat-header {
  padding: 10px 20px;
  border-bottom: 1px solid var(--border-light);
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
}
.chat-header-title {
  font-weight: 600;
  color: var(--text-primary);
  font-size: 15px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.kb-select {
  min-width: 220px;
  max-width: 320px;
  flex-shrink: 0;
}
.chat-messages {
  flex: 1;
  overflow-y: auto;
  padding: 24px 20px;
  background: var(--bg-body);
}
.chat-welcome {
  text-align: center;
  margin-top: 80px;
  color: var(--text-muted);
}
.chat-welcome h2 { font-size: 28px; margin-bottom: 12px; color: var(--text-primary); }
.chat-input-area {
  padding: 16px 20px;
  border-top: 1px solid var(--border-light);
  background: var(--bg-card);
}
.input-row { display: flex; gap: 10px; max-width: 800px; margin: 0 auto; }
.chat-input {
  flex: 1;
  padding: 10px 16px;
  border: 1px solid var(--border);
  border-radius: 12px;
  font-size: 15px;
  font-family: inherit;
  outline: none;
  background: var(--bg-body);
  color: var(--text-primary);
  transition: border-color var(--transition), box-shadow var(--transition);
}
.chat-input:focus {
  border-color: #7EC8A3;
  box-shadow: 0 0 0 3px rgba(126, 200, 163, 0.15);
}
.chat-input::placeholder { color: var(--text-muted); }

.message {
  display: flex;
  margin-bottom: 20px;
  max-width: 800px;
}
.message.user { margin-left: auto; justify-content: flex-end; }
.message-bubble {
  padding: 12px 18px;
  border-radius: 16px;
  font-size: 15px;
  line-height: 1.7;
  word-break: break-word;
  max-width: 100%;
}
.message.user .message-bubble {
  background: linear-gradient(135deg, #7EC8A3, #69B591);
  color: #fff;
  border-bottom-right-radius: 4px;
  box-shadow: 0 2px 8px rgba(126, 200, 163, 0.25);
}
.message.assistant .message-bubble {
  background: var(--bg-card);
  border: 1px solid var(--border-light);
  border-bottom-left-radius: 4px;
  color: var(--text-primary);
  box-shadow: var(--shadow-sm);
}

.citations {
  margin-top: 10px; padding: 10px 14px;
  background: var(--primary-light); border-radius: var(--radius-sm);
  font-size: 12px;
  border: 1px solid rgba(126, 200, 163, 0.15);
}
.citations summary { cursor: pointer; font-weight: 600; margin-bottom: 6px; color: #5A9E7E; }
.citation-item { padding: 6px 0; border-bottom: 1px solid rgba(126, 200, 163, 0.12); }
.citation-item:last-child { border-bottom: none; }
.citation-title { font-weight: 600; color: var(--text-primary); }
.citation-score { color: var(--text-muted); margin-left: 6px; }
.citation-content { margin-top: 2px; color: var(--text-secondary); max-height: 60px; overflow: hidden; }
.thinking-text { color: var(--text-muted); font-style: italic; }

/* ── 移动端适配 ── */
@media (max-width: 767px) {
  .chat-sidebar {
    display: none;
  }
  .chat-main {
    width: 100%;
  }
  .chat-messages {
    padding: 12px 8px;
  }
  .chat-input-area {
    padding: 10px 8px;
  }
  .input-row {
    gap: 6px;
  }
  .chat-input {
    font-size: 14px;
    padding: 8px 12px;
  }
  .message {
    max-width: 100%;
  }
  .message-bubble {
    font-size: 14px;
    padding: 10px 14px;
  }
  .chat-welcome h2 {
    font-size: 20px;
  }
  .kbs-picker {
    min-width: 180px;
    max-width: 220px;
  }
}
</style>
