<script setup>
import { ref, onMounted, onUnmounted } from 'vue'

const emit = defineEmits(['changed'])
const docs = ref([])
const uploading = ref(false)
const fileEl = ref(null)
let timer = null

const statusText = { pending: '排队中', processing: '解析入库中', done: '已完成', failed: '失败' }

async function refresh() {
  const r = await fetch('/documents')
  docs.value = await r.json()
  emit('changed')
}

onMounted(() => {
  refresh()
  timer = setInterval(refresh, 3000)
})
onUnmounted(() => clearInterval(timer))

async function upload() {
  const file = fileEl.value.files[0]
  if (!file) return
  uploading.value = true
  const form = new FormData()
  form.append('file', file)
  try {
    const r = await fetch('/documents', { method: 'POST', body: form })
    if (!r.ok) alert((await r.json()).detail || '上传失败')
    fileEl.value.value = ''
    await refresh()
  } finally {
    uploading.value = false
  }
}

async function remove(doc) {
  if (!confirm(`删除《${doc.filename}》？其所有文本块将从知识库移除。`)) return
  await fetch(`/documents/${encodeURIComponent(doc.filename)}`, { method: 'DELETE' })
  await refresh()
}
</script>

<template>
  <div class="panel">
    <div class="upload-row">
      <input type="file" accept=".pdf" ref="fileEl" />
      <button class="btn" :disabled="uploading" @click="upload">{{ uploading ? '上传中…' : '上传并入库' }}</button>
      <span style="font-size: 13px; color: #86909c">支持文字版PDF；扫描件需MinerU就绪</span>
    </div>
    <div class="doc-table">
      <div v-if="docs.length === 0" class="doc-row" style="color: #86909c">还没有文档，先上传一本手册试试</div>
      <div v-for="d in docs" :key="d.filename" class="doc-row">
        <span class="doc-name" :title="d.filename">📄 {{ d.filename }}</span>
        <span v-if="d.error" class="doc-error" :title="d.error">{{ d.error }}</span>
        <span class="badge" :class="d.status">{{ statusText[d.status] || d.status }}</span>
        <span class="doc-chunks">{{ d.chunks }} 块</span>
        <button class="btn danger" @click="remove(d)">删除</button>
      </div>
    </div>
  </div>
</template>