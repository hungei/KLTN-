/**
 * CpuModel.jsx — Real GLB CPU Loader (/models/real/amd_ryzen_7_7800x3d.glb, intel_core_i9_12900k.glb, etc.)
 */
import RealPart from './RealPart.jsx'
import { pickRealSpec } from '../../data/realModels.js'

export default function CpuModel({ data, onClick }) {
  const spec = pickRealSpec('cpu', data || { name: 'AMD Ryzen 7 7800X3D' })
  return <RealPart spec={spec} data={data} onClick={onClick} labelPos={[0, 0.3, 0.2]} />
}
