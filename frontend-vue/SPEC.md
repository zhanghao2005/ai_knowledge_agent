# Spec: 薄荷奶绿治愈系 UI 重设计

## Objective

将 AI 知识库助手前端从深紫主题重构为「薄荷奶绿治愈系」风格，功能逻辑零改动。

**用户画像**：企业员工，每天在系统里对话和查文档。需要一个视觉上让眼睛舒服、减少疲劳感的界面。

**设计关键词**：柔和、圆润、通透、呼吸感、Apple 式克制、奶绿渐变

**参考设计语言**：Apple Design、Linear、Notion、飞书 7.0

## Tech Stack

保持不变：Vue 3.4 + TypeScript + Vite 6 + Naive UI 2.41 + Pinia + Vue Router 4

改动策略：通过 **Naive UI 的 `themeOverrides`** 全局覆盖组件样式，不引入额外 CSS 框架。

## Design Tokens（色彩体系）

```css
/* 主色 — 薄荷奶绿 */
--primary:        #7EC8A3   /* 薄荷绿（按钮、选中态、强调） */
--primary-hover:  #69B591   /* 悬停 */
--primary-pressed:#5A9E7E   /* 按下 */
--primary-light:  #E8F5EE   /* 浅薄荷底（选中背景） */

/* 背景层级 */
--bg-body:        #F5F7F6   /* 页面底色（极浅灰绿） */
--bg-card:        #FFFFFF   /* 卡片白 */
--bg-elevated:    #FBFCFB   /* 悬浮层 */
--bg-sidebar:     #F0F4F2   /* 侧边栏（极浅薄荷灰） */

/* 文字 */
--text-primary:   #1A2E24   /* 主文字（深绿灰） */
--text-secondary: #6B8277   /* 二级文字 */
--text-muted:     #99ADA3   /* 辅助文字 */

/* 边框与分割 */
--border:         #DDE5E0   /* 边框（带一点绿调） */
--border-light:   #EDF2EF   /* 浅分割 */

/* 功能色 */
--success:        #7EC8A3   /* 成功 */
--warning:        #F0C17A   /* 警告（暖黄） */
--danger:         #E88B8B   /* 危险（柔和红） */
--info:           #8BB8D0   /* 信息 */

/* 圆角 */
--radius-sm:      8px
--radius-md:      12px
--radius-lg:      16px
--radius-xl:      20px

/* 阴影 — 大范围扩散产生柔和感 */
--shadow-sm:      0 1px 3px rgba(26, 46, 36, 0.04)
--shadow-md:      0 4px 16px rgba(26, 46, 36, 0.06)
--shadow-lg:      0 8px 32px rgba(26, 46, 36, 0.08)

/* 动效 */
--transition:     0.2s cubic-bezier(0.4, 0, 0.2, 1)
```

## 视觉特性清单

### 全局
- [ ] 去掉深色模式切换（只保留浅色）
- [ ] 全局 `themeOverrides` 覆盖 Naive UI 默认色彩
- [ ] body 背景色 `#F5F7F6`
- [ ] 字体：PingFang SC / Microsoft YaHei，行高 1.6

### 侧边栏
- [ ] 背景 `#F0F4F2`，右边界线
- [ ] Logo 区：薄荷绿渐变文字
- [ ] 菜单项：圆角 10px，选中态浅薄荷底色 + 薄荷绿文字
- [ ] 底部用户区：柔和分割线

### 顶栏
- [ ] 白色半透明 + backdrop-filter 模糊（玻璃拟态）
- [ ] 头像：薄荷绿底色
- [ ] 角色标签：浅薄荷底 + 深绿文字

### 卡片（全局）
- [ ] 白色背景，圆角 16px
- [ ] shadow-md 阴影
- [ ] hover 时轻微上浮 + 阴影加深
- [ ] 卡片间距 20px

### 按钮
- [ ] 主按钮：薄荷绿渐变（#7EC8A3 → #69B591），白色文字
- [ ] 次按钮：浅灰底（#EDF2EF），深绿文字
- [ ] 危险按钮：柔和红（#E88B8B）
- [ ] 圆角 10px

### 对话页
- [ ] 对话列表：和侧边栏风格统一
- [ ] 用户气泡：浅薄荷绿背景，圆角 16px（右下角 4px）
- [ ] AI 气泡：白色卡片 + 细边框，圆角 16px（左下角 4px）
- [ ] 输入框：白色 + 柔和阴影，圆角 14px
- [ ] 流式光标：薄荷绿闪烁
- [ ] Markdown 代码块：浅灰绿背景

### 表单/输入框
- [ ] 输入框圆角 10px
- [ ] focus 态：薄荷绿边框 + 浅绿光晕
- [ ] 标签文字：深绿灰色

### 状态标签
- [ ] 胶囊形（border-radius: 12px）
- [ ] 柔和配色对应各状态

### 弹窗
- [ ] 圆角 16px
- [ ] 柔和阴影 + 轻微 backdrop 遮罩（rgba(26,46,36,0.15)）

### 动效
- [ ] 页面切换：fade + 轻微上移
- [ ] 卡片 hover：transform translateY(-2px) + shadow 加深
- [ ] 按钮点击：scale(0.97)
- [ ] Toast 通知：从右上滑入

## Commands

```bash
# 开发
cd frontend-vue && npm run dev

# 类型检查
npx vue-tsc -b --noEmit

# 构建
npm run build

# 预览构建产物
npm run preview
```

## Project Structure（改动范围）

```
frontend-vue/
├── src/
│   ├── styles/
│   │   └── theme.ts          ← 新增：Naive UI themeOverrides 配置
│   ├── styles/global.css     ← 修改：全局样式变量 + body 背景
│   ├── App.vue               ← 修改：移除深色模式，简化配置
│   ├── stores/theme.ts       ← 修改或删除：不再需要深色切换
│   ├── layouts/
│   │   ├── AuthLayout.vue    ← 修改：登录页背景渐变改薄荷绿
│   │   └── DefaultLayout.vue ← 修改：侧边栏+顶栏配色重写
│   └── views/                ← 所有页面样式重写（只改 <style scoped>）
│       ├── login/LoginView.vue
│       ├── dashboard/DashboardView.vue
│       ├── chat/ChatView.vue
│       ├── knowledge/KnowledgeBaseList.vue
│       ├── knowledge/DocumentList.vue
│       ├── agents/AgentList.vue
│       ├── admin/UserList.vue
│       ├── admin/CompanyList.vue
│       └── admin/DepartmentList.vue
```

**不改的文件**：router、stores/auth.ts、api/*、utils/*、所有 `<script setup>` 逻辑

## Code Style（关键示例）

改造方式是 Naive UI 的 `themeOverrides` + scoped CSS。核心示例：

```typescript
// styles/theme.ts — Naive UI 全局主题覆盖
import type { GlobalThemeOverrides } from "naive-ui";

export const themeOverrides: GlobalThemeOverrides = {
  common: {
    primaryColor: "#7EC8A3",
    primaryColorHover: "#69B591",
    primaryColorPressed: "#5A9E7E",
    primaryColorSuppl: "#69B591",
    borderRadius: "10px",
  },
  Button: {
    borderRadiusMedium: "10px",
    textColorPrimary: "#FFFFFF",
  },
  Card: {
    borderRadius: "16px",
    paddingMedium: "24px",
  },
  Input: {
    borderRadius: "10px",
    borderFocus: "#7EC8A3",
    boxShadowFocus: "0 0 0 2px rgba(126, 200, 163, 0.2)",
  },
  // ... 其他组件覆盖
};
```

```vue
<!-- 组件内 scoped 样式示例 — 卡片 -->
<style scoped>
.card {
  background: #FFFFFF;
  border-radius: 16px;
  padding: 24px;
  box-shadow: 0 4px 16px rgba(26, 46, 36, 0.06);
  transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1);
}
.card:hover {
  transform: translateY(-2px);
  box-shadow: 0 8px 32px rgba(26, 46, 36, 0.08);
}
</style>
```

## Testing Strategy

**视觉验证**（无自动化视觉测试）：

- [ ] `npm run dev` 启动，逐页浏览确认配色一致
- [ ] 每个页面检查：卡片圆角、阴影、按钮颜色、hover 效果、文字层级
- [ ] 对话页功能验证：发送消息、SSE 流式、引用展示、删除对话
- [ ] 表单验证：知识库新建/编辑、文档上传、Agent 配置
- [ ] 响应式：缩小浏览器宽度确认布局不崩
- [ ] `npx vue-tsc -b --noEmit` 零类型错误

## Boundaries

### Always Do
- 只改 `<style scoped>` 块和全局主题配置，不动任何 `<script setup>` 逻辑
- 所有页面统一用一个 `theme.ts` 导出的主题配置
- 改完后运行类型检查和构建验证

### Ask First
- 新增第三方依赖（如额外的图标库、CSS 框架）
- 改动路由或组件结构
- 修改后端代码

### Never Do
- 改动任何 API 调用或业务逻辑
- 添加/删除页面功能
- 修改 router、stores、api 目录下的文件

## 改动清单（按文件）

| # | 文件 | 改动类型 | 说明 |
|---|------|---------|------|
| 1 | `styles/theme.ts` | **新增** | Naive UI themeOverrides 全局主题配置 |
| 2 | `styles/global.css` | 重写 | 薄荷绿 CSS 变量 + body 背景 |
| 3 | `App.vue` | 修改 | 去掉深色模式、引入 themeOverrides |
| 4 | `stores/theme.ts` | 删除 | 不再需要深色切换 |
| 5 | `layouts/AuthLayout.vue` | 修改 | 背景渐变改薄荷绿 |
| 6 | `layouts/DefaultLayout.vue` | 修改 | 侧边栏+顶栏配色重写 |
| 7 | `views/login/LoginView.vue` | 修改 | 卡片+按钮+表单样式 |
| 8 | `views/dashboard/DashboardView.vue` | 修改 | 仪表盘卡片样式 |
| 9 | `views/chat/ChatView.vue` | 修改 | 聊天气泡+输入框样式 |
| 10 | `views/knowledge/KnowledgeBaseList.vue` | 修改 | 知识库卡片样式 |
| 11 | `views/knowledge/DocumentList.vue` | 修改 | 上传区+文档列表样式 |
| 12 | `views/agents/AgentList.vue` | 修改 | Agent 卡片样式 |
| 13 | `views/admin/UserList.vue` | 修改 | 用户管理列表样式 |
| 14 | `views/admin/CompanyList.vue` | 修改 | 公司管理样式 |
| 15 | `views/admin/DepartmentList.vue` | 修改 | 部门管理样式 |

## Success Criteria

- [ ] 所有页面视觉统一为薄荷奶绿配色
- [ ] 卡片圆角 16px、柔和阴影、hover 微动效
- [ ] 侧边栏浅薄荷灰 + 选中态薄荷绿
- [ ] Naive UI 组件（按钮、输入框、弹窗、标签等）全局配色统一
- [ ] 对话页气泡设计精致（用户薄荷绿底、AI 白色卡片）
- [ ] 无深色模式残留
- [ ] `vue-tsc` 类型检查零错误
- [ ] `vite build` 构建成功
- [ ] 所有页面功能正常（对话 SSE、文档上传、表单提交等）

## Open Questions

- 无。所有设计决策已确认。

---

**Spec 状态**：待确认 → 确认后开始执行 15 个文件的改动
