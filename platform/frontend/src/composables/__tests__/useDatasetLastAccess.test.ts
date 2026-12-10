import { describe, it, expect } from 'vitest'
import { createDatasetLastAccess } from '../useDatasetLastAccess'

function createMemoryStorage() {
  const values = new Map<string, string>()
  return {
    getItem: (key: string) => values.get(key) ?? null,
    setItem: (key: string, value: string) => values.set(key, String(value)),
    removeItem: (key: string) => values.delete(key),
    clear: () => values.clear(),
  }
}

describe('createDatasetLastAccess', () => {
  it('reads v1 only for its project and writes the matching access in slot format', () => {
    const storage = createMemoryStorage()
    storage.setItem('fin_dataset_last', JSON.stringify({
      projectId: 1,
      caseId: 5,
      datasetId: 9,
      nodeId: 'request',
    }))
    const lastAccess = createDatasetLastAccess(() => storage)

    const restored = lastAccess.readSlot('user|1', 1)
    expect(restored).toEqual({
      caseId: 5,
      cases: { '5': { datasetId: 9, nodeId: 'request' } },
    })
    expect(lastAccess.readSlot('user|2', 2)).toEqual({})

    lastAccess.write('user|1', restored.caseId, lastAccess.caseAccess('user|1', 1, 5))
    expect(JSON.parse(storage.getItem('fin_dataset_last')!)).toEqual({
      slots: {
        'user|1': { caseId: 5, cases: { '5': { datasetId: 9, nodeId: 'request' } } },
      },
    })
  })

  it('folds v2 flat slots and reads v3 case memories independently', () => {
    const storage = createMemoryStorage()
    storage.setItem('fin_dataset_last', JSON.stringify({
      slots: {
        'user|1': { caseId: 5, datasetId: 9, nodeId: 'request' },
        'user|2': {
          caseId: 10,
          cases: {
            '5': { datasetId: 7, nodeId: 'legacy-case' },
            '10': { datasetId: 8, nodeId: 'confirm' },
          },
        },
      },
    }))
    const lastAccess = createDatasetLastAccess(() => storage)

    expect(lastAccess.readSlot('user|1', 1)).toEqual({
      caseId: 5,
      cases: { '5': { datasetId: 9, nodeId: 'request' } },
    })
    expect(lastAccess.caseAccess('user|2', 2, 5)).toEqual({ datasetId: 7, nodeId: 'legacy-case' })
    expect(lastAccess.caseAccess('user|2', 2, 10)).toEqual({ datasetId: 8, nodeId: 'confirm' })
  })

  it('writes one case without overwriting other cases or user/project slots', () => {
    const storage = createMemoryStorage()
    storage.setItem('fin_dataset_last', JSON.stringify({
      slots: {
        'user|1': { caseId: 5, datasetId: 9, nodeId: 'request' },
        'other-user|1': { caseId: 20, cases: { '20': { datasetId: 30, nodeId: 'other' } } },
      },
    }))
    const lastAccess = createDatasetLastAccess(() => storage)

    lastAccess.write('user|1', 10, { datasetId: 8, nodeId: 'confirm' })

    const stored = JSON.parse(storage.getItem('fin_dataset_last')!)
    expect(stored.slots['user|1']).toEqual({
      caseId: 10,
      cases: {
        '5': { datasetId: 9, nodeId: 'request' },
        '10': { datasetId: 8, nodeId: 'confirm' },
      },
    })
    expect(stored.slots['other-user|1']).toEqual({
      caseId: 20,
      cases: { '20': { datasetId: 30, nodeId: 'other' } },
    })
    expect(lastAccess.caseAccess('user|1', 1, 5)).toEqual({ datasetId: 9, nodeId: 'request' })
    expect(lastAccess.caseAccess('user|1', 1, 10)).toEqual({ datasetId: 8, nodeId: 'confirm' })
  })
})
