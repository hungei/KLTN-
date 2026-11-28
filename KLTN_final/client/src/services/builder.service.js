import { requestJson } from './api.js'

/**
 * Fetch all builder specs (normalized data + prices) from backend.
 * Returns dict keyed by componentType.
 */
export async function getBuilderSpecs() {
  const { data } = await requestJson('get', '/builder/specs')
  return data
}

/**
 * Enhanced compatibility check using normalized spec data.
 * @param {Object} selections - Dict keyed by componentType, value is product obj with specs
 */
export async function checkBuilderCompatibility(selections) {
  const { data } = await requestJson('post', '/builder/check-compatibility', {
    data: { selections }
  })
  return data
}
