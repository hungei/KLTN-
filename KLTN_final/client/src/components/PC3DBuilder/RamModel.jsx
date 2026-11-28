/**
 * RamModel.jsx — Real GLB Gaming RAM Modules Loader (/models/real/corsair_dominator_rgb_ram.glb, ram_g-radient, xpg_d41, crucial)
 */
import RealPart from './RealPart.jsx'
import { pickRealSpec } from '../../data/realModels.js'

export default function RamModel({
  data,
  rgbThemeKey = 'cyberpunk',
  slots = null,
  onClick
}) {
  const spec = pickRealSpec('ram', data || { name: 'Corsair Dominator RGB DDR5' })

  const positions = slots && slots.length >= 4
    ? [slots[1], slots[3]].map(([x, y]) => [x, y, 0.02])
    : [[0.39, 0.27, 0.02], [0.51, 0.27, 0.02]]

  // If the GLB model is already a dual-channel kit (e.g. xpg_d41_dual_kit_ram.glb), place it once at the midpoint
  if (spec?.isDualKit) {
    const midX = (positions[0][0] + positions[1][0]) / 2
    const midY = positions[0][1]
    return (
      <group position={[midX, midY, 0.02]}>
        <RealPart
          spec={spec}
          data={data}
          rgbThemeKey={rgbThemeKey}
          onClick={onClick}
          name={data?.name}
          labelPos={[0, 0.45, 0.2]}
        />
      </group>
    )
  }

  return (
    <group>
      {positions.map((pos, index) => (
        <group key={`ram-${index}`} position={pos}>
          <RealPart
            spec={spec}
            data={index === 0 ? data : null}
            rgbThemeKey={rgbThemeKey}
            onClick={onClick}
            name={data?.name}
            labelPos={[0, 0.45, 0.2]}
          />
        </group>
      ))}
    </group>
  )
}
