/**
 * MainboardModel.jsx — Real GLB Motherboard Loader (/models/real/x570_prime_motherboard_hq_pbr.glb, msi_b550, msi_b450)
 */
import RealPart from './RealPart.jsx'
import { pickRealSpec } from '../../data/realModels.js'

export default function MainboardModel({
  data,
  rgbThemeKey = 'cyberpunk',
  onClick,
  children
}) {
  const realSpec = pickRealSpec('motherboard', data || { name: 'ASUS Prime X570-Pro' })

  return (
    <group>
      {realSpec && (
        <RealPart
          spec={realSpec}
          data={data}
          rgbThemeKey={rgbThemeKey}
          onClick={onClick}
          labelPos={[0, 0.2, 0.4]}
        />
      )}
      {children}
    </group>
  )
}
