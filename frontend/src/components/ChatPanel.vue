<script setup>
import { ref, onMounted, nextTick } from 'vue'

const messages = ref([])
const input = ref('')
const busy = ref(false)
const listEl = ref(null)

let sessionId = localStorage.getItem('rag_session')
if (!sessionId) {
  sessionId = crypto.randomUUID()
  localStorage.setItem('rag_session', sessionId)
}

onMounted(async () => {
  const r = await fetch(`/sessions/${sessionId}/messages`)
  const history = await r.json()
  messages.value = history.map(m => ({ role: m.role, content: m.content, sources: m.sources }))
  scrollBottom()
})

function scrollBottom() {
  nextTick(() => {
    if (listEl.value) listEl.value.scrollTop = listEl.value.scrollHeight
  })
}

async function send() {
  const question = input.value.trim()
  if (!question || busy.value) return
  input.value = ''
  busy.value = true
  messages.value.push({ role: 'user', content: question })
  const reply = { role: 'assistant', content: '', sources: [] }
  messages.value.push(reply)
  scrollBottom()

  try {
    const resp = await fetch('/chat/stream', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ question, session_id: sessionId }),
    })
    const reader = resp.body.getReader()
    const decoder = new TextDecoder()
    let buffer = ''
    while (true) {
      const { done, value } = await reader.read()
      if (done) break
      buffer += decoder.decode(value, { stream: true })
      const lines = buffer.split('\n')
      buffer = lines.pop()
      for (const line of lines) {
        if (!line.startsWith('data: ')) continue
        const evt = JSON.parse(line.slice(6))
        if (evt.type === 'sources') reply.sources = evt.sources
        else if (evt.type === 'delta') reply.content += evt.content
      }
      scrollBottom()
    }
  } catch (e) {
    reply.content = reply.content || '请求失败，请确认后端服务已启动。'
  } finally {
    busy.value = false
    scrollBottom()
  }
}

function newSession() {
  sessionId = crypto.randomUUID()
  localStorage.setItem('rag_session', sessionId)
  messages.value = []
}

function onKeydown(e) {
  if (e.key === 'Enter' && !e.shiftKey) {
    e.preventDefault()
    send()
  }
}
</script>

<template>
  <div class="panel">
    <div class="messages" ref="listEl">
      <div v-if="messages.length === 0" class="empty-hint">
        上传文档后，在这里提问<br />
        例如："万用表怎么测量电阻？"、"第一次开机怎么选语言？"
      </div>
      <div v-for="(m, i) in messages" :key="i" class="msg" :class="m.role">
        <div class="bubble">
          {{ m.content }}<span v-if="busy && i === messages.length - 1 && m.role === 'assistant'">▌</span>
          <div v-if="m.sources && m.sources.length" class="sources">
            <span v-for="(s, j) in m.sources" :key="j" class="source-chip">
              📄 {{ s.source }} · 第{{ s.page }}页
            </span>
          </div>
        </div>
      </div>
    </div>
    <div class="input-bar">
      <textarea v-model="input" placeholder="输入问题，Enter 发送，Shift+Enter 换行" @keydown="onKeydown"></textarea>
      <button class="btn" :disabled="busy || !input.trim()" @click="send">{{ busy ? '回答中…' : '发送' }}</button>
      <button class="btn ghost" @click="newSession" title="清空并开始新会话">新会话</button>
    </div>
  </div>
</template>