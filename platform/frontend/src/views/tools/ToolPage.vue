<template>
  <div class="tool-page">
    <el-card shadow="never" class="main-card">
      <template #header>
        <div class="card-head">
          <router-link to="/tools" class="back-link" aria-label="返回工具箱">
            <el-icon><ArrowLeft /></el-icon>
            <span>工具箱</span>
          </router-link>
          <div class="heading-copy">
            <h1 class="title">{{ title }}</h1>
            <p v-if="sub" class="sub">{{ sub }}</p>
          </div>
        </div>
      </template>
      <slot />
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ArrowLeft } from '@element-plus/icons-vue'

defineProps<{ title: string; sub?: string }>()
</script>

<style scoped>
.tool-page {
  padding: 20px;
  height: 100%;
  overflow: auto;
  background: var(--app-bg);
}
.main-card {
  max-width: 1280px;
  margin: 0 auto;
}
.card-head {
  display: flex;
  align-items: center;
  gap: 18px;
  flex-wrap: wrap;
}
.heading-copy {
  min-width: 0;
}
.back-link {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 7px 9px;
  border-radius: var(--app-radius-sm);
  color: var(--app-text-muted);
  font-size: 12px;
  text-decoration: none;
  white-space: nowrap;
  transition: color 0.15s ease, background 0.15s ease;
}
.back-link:hover,
.back-link:focus-visible {
  color: var(--app-primary);
  background: color-mix(in srgb, var(--app-primary) 10%, transparent);
  outline: none;
}
.card-head .title {
  margin: 0;
  font-size: 20px;
  line-height: 1.3;
  font-weight: 650;
  color: var(--app-text);
}
.card-head .sub {
  margin: 4px 0 0;
  font-size: 13px;
  color: var(--app-text-muted);
  line-height: 1.5;
}
</style>
