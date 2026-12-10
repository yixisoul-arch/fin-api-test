const LAST_KEY = 'fin_dataset_last'

export type DatasetCaseMemory = { datasetId?: number; nodeId?: string }
export type DatasetSlotMemory = { caseId?: number; cases?: Record<string, DatasetCaseMemory> }

type StorageLike = Pick<Storage, 'getItem' | 'setItem'>
type StorageProvider = () => StorageLike

export function createDatasetLastAccess(getStorage: StorageProvider, storageKey = LAST_KEY) {
  function foldSlot(slot: unknown): DatasetSlotMemory {
    if (!slot || typeof slot !== 'object') return {}
    const value = slot as Record<string, unknown>
    if (value.cases && typeof value.cases === 'object') return value as DatasetSlotMemory
    if (typeof value.caseId !== 'number') return {}
    if (value.datasetId === undefined) return { caseId: value.caseId }
    return {
      caseId: value.caseId,
      cases: {
        [String(value.caseId)]: {
          datasetId: value.datasetId as number,
          nodeId: value.nodeId as string | undefined,
        },
      },
    }
  }

  function readSlot(slotKey: string, projectId: unknown): DatasetSlotMemory {
    try {
      const raw = JSON.parse(getStorage().getItem(storageKey) || '{}')
      if (!raw || typeof raw !== 'object' || Array.isArray(raw)) return {}
      if (raw.projectId !== undefined) {
        return raw.projectId === projectId ? foldSlot(raw) : {}
      }
      return foldSlot(raw.slots?.[slotKey])
    } catch {
      return {}
    }
  }

  function caseAccess(slotKey: string, projectId: unknown, caseId: number | null | undefined): DatasetCaseMemory {
    if (!caseId) return {}
    const memory = readSlot(slotKey, projectId).cases?.[String(caseId)]
    return memory && typeof memory === 'object' ? memory : {}
  }

  function write(slotKey: string, caseId: number | undefined, memory: DatasetCaseMemory) {
    try {
      const storage = getStorage()
      const raw = JSON.parse(storage.getItem(storageKey) || '{}')
      const slots = raw?.slots && typeof raw.slots === 'object'
        ? raw.slots as Record<string, unknown>
        : {}
      const previous = foldSlot(slots[slotKey])
      const cases: Record<string, DatasetCaseMemory> = { ...(previous.cases || {}) }
      if (caseId !== undefined) cases[String(caseId)] = memory
      slots[slotKey] = { caseId, cases }
      storage.setItem(storageKey, JSON.stringify({ slots }))
    } catch {
      // Storage failures are intentionally ignored, matching the view's previous behavior.
    }
  }

  return { readSlot, caseAccess, write }
}
