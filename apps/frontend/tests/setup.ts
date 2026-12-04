import '@testing-library/jest-dom/vitest'
import { randomUUID } from 'node:crypto'

// vmThreads exposes Node's process-wide channels to otherwise independent jsdom files.
// Keep tabs in one simulated browser connected without signing out other tests' users.
const NativeBroadcastChannel = globalThis.BroadcastChannel
if (typeof NativeBroadcastChannel === 'function') {
  const browserId = randomUUID()
  globalThis.BroadcastChannel = class extends NativeBroadcastChannel {
    constructor(name: string) {
      super(`${browserId}:${name}`)
    }
  }
}
