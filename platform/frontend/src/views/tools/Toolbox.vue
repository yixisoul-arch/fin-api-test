<template>
  <div class="toolbox">
    <header class="page-head">
      <h1>工具箱</h1>
    </header>
    <nav class="tool-grid" aria-label="可用工具">
        <router-link
          v-for="t in TOOLS"
          :key="t.path"
          class="tool-card"
          :to="t.path"
        >
          <div class="tool-icon">
            <el-icon :size="22"><component :is="t.icon" /></el-icon>
          </div>
          <div class="tool-main">
            <div class="tool-name">{{ t.name }}</div>
            <div class="tool-desc">{{ t.desc }}</div>
          </div>
          <el-icon class="tool-arrow"><ArrowRight /></el-icon>
        </router-link>
    </nav>
  </div>
</template>

<script setup lang="ts">
import { ArrowRight } from '@element-plus/icons-vue'
import { TOOLS } from '@/constants/tools'
</script>

<style scoped>
.toolbox {
  padding: 22px 24px;
  height: 100%;
  overflow: auto;
  background: var(--app-bg);
}
.page-head {
  max-width: 1280px;
  margin: 0 auto;
  padding: 2px 0 18px;
}
.page-head h1 {
  margin: 0;
  font-size: 24px;
  line-height: 1.3;
  font-weight: 650;
  color: var(--app-text);
}
.tool-grid {
  max-width: 1280px;
  margin: 0 auto;
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
  gap: 14px;
}
.tool-card {
  display: flex;
  align-items: center;
  gap: 12px;
  min-height: 88px;
  padding: 16px 18px;
  border: 1px solid var(--app-border);
  border-radius: var(--app-radius-sm);
  background: var(--app-card);
  color: inherit;
  text-decoration: none;
  transition: border-color 0.18s ease, background 0.18s ease, box-shadow 0.18s ease, transform 0.18s ease;
}
.tool-card:hover,
.tool-card:focus-visible {
  border-color: var(--app-primary);
  background: color-mix(in srgb, var(--app-primary) 4%, transparent);
  outline: 2px solid color-mix(in srgb, var(--app-primary) 35%, transparent);
  outline-offset: 1px;
}
.tool-card:hover {
  box-shadow: 0 5px 14px rgb(28 39 60 / 7%);
  transform: translateY(-1px);
}
.tool-card:focus-visible .tool-name {
  color: var(--app-primary);
}
.tool-icon {
  flex-shrink: 0;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 42px;
  height: 42px;
  border-radius: var(--app-radius-sm);
  color: var(--app-primary);
  background: color-mix(in srgb, var(--app-primary) 10%, transparent);
}
.tool-main {
  flex: 1;
  min-width: 0;
}
.tool-name {
  font-size: 14px;
  font-weight: 600;
  color: var(--app-text);
}
.tool-desc {
  margin-top: 3px;
  font-size: 13px;
  color: var(--app-text-muted);
  line-height: 1.5;
  /* 两行截断：长描述不撑爆卡片 */
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}
.tool-arrow {
  flex-shrink: 0;
  color: var(--app-text-faint);
  transition: transform 0.18s ease, color 0.18s ease;
}
.tool-card:hover .tool-arrow {
  transform: translateX(3px);
  color: var(--app-primary);
}
@media (prefers-reduced-motion: reduce) {
  .tool-arrow,
  .tool-card {
    transition: none;
  }
  .tool-card:hover {
    transform: none;
  }
}
</style>
