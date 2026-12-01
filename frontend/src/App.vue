<script setup>
import { ref, onMounted } from 'vue'
import ChatPanel from './components/ChatPanel.vue'
import DocsPanel from './components/DocsPanel.vue'

const tab = ref('chat')
const chunks = ref(0)

async function refreshStats() {
  const r = await fetch('/stats')
  chunks.value = (await r.json()).chunks
}

onMounted(() => {
  refreshStats()
  setInterval(refreshStats, 10000)
})
</script>

<template>
  <div class="header">
    <h1>📚 文档问答知识库</h1>
    <div class="tabs">
      <button class="tab" :class="{ active: tab === 'chat' }" @click="tab = 'chat'">问答</button>
      <button class="tab" :class="{ active: tab === 'docs' }" @click="tab = 'docs'">文档管理</button>
    </div>
    <span class="stats">知识库共 {{ chunks }} 个文本块</span>
  </div>
  <div class="main">
    <ChatPanel v-show="tab === 'chat'" />
    <DocsPanel v-if="tab === 'docs'" @changed="refreshStats" />
  </div>
</template>