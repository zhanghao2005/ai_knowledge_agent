<script setup lang="ts">
import { computed } from "vue";
import { marked } from "marked";

const props = withDefaults(
  defineProps<{
    content: string;
    inline?: boolean;
  }>(),
  { inline: false }
);

// 自定义 renderer，为 markdown 元素添加语义化 CSS class
function createRenderer() {
  const r = new marked.Renderer();

  // 表格 → Naive UI NTable 风格
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  r.table = function (token: any) {
    const headerCells = token.header;
    const rowCells = token.rows;

    let headerHtml = "";
    if (headerCells) {
      headerHtml =
        "<thead><tr>" +
        headerCells.map((cell: { text: string }) => `<th>${cell.text}</th>`).join("") +
        "</tr></thead>";
    }
    let bodyHtml = "";
    if (rowCells) {
      bodyHtml =
        "<tbody>" +
        rowCells
          .map(
            (row: Array<{ text: string }>) =>
              "<tr>" +
              row.map((cell) => `<td>${cell.text}</td>`).join("") +
              "</tr>"
          )
          .join("") +
        "</tbody>";
    }
    return `<div class="md-table-wrapper"><table class="md-table">${headerHtml}${bodyHtml}</table></div>`;
  };

  // 引用块 → Naive UI NCard 风格
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  r.blockquote = function (this: any, token: any) {
    const body = this.parser.parse(token.tokens ?? []);
    return `<blockquote class="md-card">${body}</blockquote>`;
  };

  // 行内代码 → Naive UI NTag 风格
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  r.codespan = function (token: any) {
    return `<code class="md-tag">${token.text}</code>`;
  };

  // 代码块
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  r.code = function (token: any) {
    const lang = token.lang;
    const langLabel = lang ? `<span class="md-code-lang">${lang}</span>` : "";
    return `<div class="md-code-block">${langLabel}<pre><code class="md-code">${token.text}</code></pre></div>`;
  };

  // 标题
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  r.heading = function (token: any) {
    const depth = token.depth;
    const cls =
      depth <= 2 ? "md-heading-lg" : depth === 3 ? "md-heading-md" : "md-heading-sm";
    return `<h${depth} class="${cls}">${token.text}</h${depth}>`;
  };

  // 链接（新窗口打开）
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  r.link = function (token: any) {
    const title = token.title;
    const titleAttr = title ? ` title="${title}"` : "";
    return `<a href="${token.href}"${titleAttr} target="_blank" rel="noopener" class="md-link">${token.text}</a>`;
  };

  // 图片
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  r.image = function (token: any) {
    const title = token.title;
    const titleAttr = title ? ` title="${title}"` : "";
    return `<img src="${token.href}" alt="${token.text}"${titleAttr} class="md-image" />`;
  };

  // 强调
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  r.strong = function (token: any) {
    return `<strong class="md-strong">${token.text}</strong>`;
  };

  return r;
}

const renderer = createRenderer();

const renderedHtml = computed(() => {
  if (!props.content) return "";
  marked.setOptions({ breaks: true, gfm: true });
  if (props.inline) {
    return marked.parseInline(props.content, { renderer }) as string;
  }
  return marked.parse(props.content, { renderer }) as string;
});
</script>

<template>
  <div class="markdown-renderer" v-html="renderedHtml"></div>
</template>

<style scoped>
.markdown-renderer {
  word-break: break-word;
  line-height: 1.75;
}
</style>
