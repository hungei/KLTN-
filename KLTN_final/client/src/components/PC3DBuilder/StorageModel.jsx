/**
 * StorageModel.jsx — Real GLB Storage Loader (/models/real/ssd_kit_-_samsung.glb, storage_ssd_hdd_m.2.glb, wd_green_1tb_hard_disk_hdd.glb)
 */
import RealPart from './RealPart.jsx'
import { pickRealSpec } from '../../data/realModels.js'

export default function StorageModel({ data, onClick }) {
  const spec = pickRealSpec('storage', data || { name: 'Samsung 990 PRO M.2 NVMe' })
  return <RealPart spec={spec} data={data} onClick={onClick} labelPos={[0, 0.3, 0.3]} />
}
