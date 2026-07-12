<script setup lang="ts">
import { ref, watch } from "vue";
import { useRouter } from "vue-router";
import {
  NCard,
  NTabs,
  NTabPane,
  NForm,
  NFormItem,
  NInput,
  NButton,
  NSelect,
  NSpace,
  useMessage,
} from "naive-ui";
import { useAuthStore } from "@/stores/auth";
import { login, register, listDepartments } from "@/api/auth";

const router = useRouter();
const auth = useAuthStore();
const message = useMessage();

const tab = ref<"login" | "register">("login");

// 登录表单
const loginForm = ref({ username: "", password: "" });
const loginLoading = ref(false);

async function handleLogin() {
  loginLoading.value = true;
  try {
    const data = await login(loginForm.value.username, loginForm.value.password);
    auth.setTokens(data.access_token, data.refresh_token);
    auth.setUser(data.user);
    message.success("登录成功");
    router.push("/chat");
  } catch (e: unknown) {
    message.error((e as Error).message || "登录失败");
  } finally {
    loginLoading.value = false;
  }
}

// 注册表单
const registerForm = ref({
  username: "",
  password: "",
  department_id: null as string | null,
});
const registerLoading = ref(false);
const departmentOptions = ref<Array<{ label: string; value: string }>>([]);
const departmentsLoading = ref(false);

async function loadDepartments() {
  departmentsLoading.value = true;
  try {
    const depts = await listDepartments("xiaohao");
    departmentOptions.value = depts.map((d) => ({ label: d.name, value: d.id }));
  } catch {
    message.error("加载部门列表失败");
  } finally {
    departmentsLoading.value = false;
  }
}

// 切换到注册页时加载部门
watch(tab, (val) => {
  if (val === "register" && departmentOptions.value.length === 0) {
    loadDepartments();
  }
});

async function handleRegister() {
  if (!registerForm.value.department_id) {
    message.warning("请选择所属部门");
    return;
  }
  registerLoading.value = true;
  try {
    await register({
      username: registerForm.value.username,
      password: registerForm.value.password,
      department_id: registerForm.value.department_id,
    });
    message.success("注册成功，请登录");
    tab.value = "login";
    loginForm.value.username = registerForm.value.username;
    registerForm.value = { username: "", password: "", department_id: null };
  } catch (e: unknown) {
    message.error((e as Error).message || "注册失败");
  } finally {
    registerLoading.value = false;
  }
}
</script>

<template>
  <div class="login-page">
    <NCard style="width: 420px; max-width: 90vw; border-radius: 16px">
      <div class="login-title">小浩公司知识库助手</div>

      <NTabs v-model:value="tab" animated style="margin-bottom: 8px">
        <NTabPane name="login" tab="登录" />
        <NTabPane name="register" tab="注册" />
      </NTabs>

      <!-- 登录表单 -->
      <NForm v-if="tab === 'login'" @submit.prevent="handleLogin">
        <NFormItem label="用户名">
          <NInput
            v-model:value="loginForm.username"
            placeholder="请输入用户名"
            :disabled="loginLoading"
          />
        </NFormItem>
        <NFormItem label="密码">
          <NInput
            v-model:value="loginForm.password"
            type="password"
            placeholder="请输入密码"
            :disabled="loginLoading"
            @keyup.enter="handleLogin"
          />
        </NFormItem>
        <NButton
          type="primary"
          block
          :loading="loginLoading"
          @click="handleLogin"
          style="border-radius: 8px"
        >
          登录
        </NButton>
      </NForm>

      <!-- 注册表单 -->
      <NForm v-if="tab === 'register'" @submit.prevent="handleRegister">
        <NFormItem label="用户名" required>
          <NInput
            v-model:value="registerForm.username"
            placeholder="2-100 个字符"
            :disabled="registerLoading"
          />
        </NFormItem>
        <NFormItem label="密码" required>
          <NInput
            v-model:value="registerForm.password"
            type="password"
            placeholder="至少 6 个字符"
            :disabled="registerLoading"
          />
        </NFormItem>
        <NFormItem label="部门" required>
          <NSelect
            v-model:value="registerForm.department_id"
            :options="departmentOptions"
            placeholder="请选择所属部门"
            :loading="departmentsLoading"
            :disabled="registerLoading"
          />
        </NFormItem>
        <NButton
          type="primary"
          block
          :loading="registerLoading"
          @click="handleRegister"
          style="border-radius: 8px"
        >
          注册
        </NButton>
      </NForm>
    </NCard>
  </div>
</template>

<style scoped>
.login-page {
  height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
}
.login-title {
  text-align: center;
  font-size: 24px;
  font-weight: 700;
  margin-bottom: 20px;
  background: linear-gradient(135deg, #7EC8A3 0%, #5A9E7E 100%);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
}
</style>
