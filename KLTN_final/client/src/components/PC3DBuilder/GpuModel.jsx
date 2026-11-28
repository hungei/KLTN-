/**
 * GpuModel.jsx — Real GLB Graphics Card Loader (/models/real/asus_rog_geforce_rtx_4090_v2.0.glb, rtx_5070, msi_5070, rx_480)
 */
import RealPart from './RealPart.jsx'
import { pickRealSpec } from '../../data/realModels.js'

export default function GpuModel({
  data,
  isVertical = false,
  rgbThemeKey = 'cyberpunk',
  onClick
}) {
  const spec = pickRealSpec('gpu', data || { name: 'ASUS ROG Strix GeForce RTX 4090' }, { vertical: isVertical })

  return (
    <RealPart
      spec={spec}
      data={data}
      vertical={isVertical}
      rgbThemeKey={rgbThemeKey}
      onClick={onClick}
      labelPos={[0, 0.45, 0.45]}
    />
  )
}
