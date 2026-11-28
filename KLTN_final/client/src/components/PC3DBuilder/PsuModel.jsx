/**
 * PsuModel.jsx — Real GLB ATX Power Supply Unit Loader (/models/real/m1000_inspired_by_corsair_hx1000_free.glb)
 */
import RealPart from './RealPart.jsx'
import { pickRealSpec } from '../../data/realModels.js'

export default function PsuModel({ data, onClick }) {
  const spec = pickRealSpec('psu', data || { name: 'Corsair HX1000 1000W' })
  return <RealPart spec={spec} data={data} onClick={onClick} labelPos={[0, 0.4, 0.4]} />
}
