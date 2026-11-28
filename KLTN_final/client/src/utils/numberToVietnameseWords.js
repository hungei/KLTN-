// Utility chuyển đổi số tiền thành chữ tiếng Việt chuẩn xác
const DIGITS = ['không', 'một', 'hai', 'ba', 'bốn', 'năm', 'sáu', 'bảy', 'tám', 'chín']
const TIEN_VI = ['', 'nghìn', 'triệu', 'tỷ', 'nghìn tỷ', 'triệu tỷ']

function readThreeDigits(threeDigits, isFirstGroup) {
  const hundreds = Math.floor(threeDigits / 100)
  const tens = Math.floor((threeDigits % 100) / 10)
  const ones = threeDigits % 10

  let result = ''

  if (hundreds > 0 || !isFirstGroup) {
    result += DIGITS[hundreds] + ' trăm '
  }

  if (tens > 1) {
    result += DIGITS[tens] + ' mươi '
    if (ones === 1) {
      result += 'mốt '
    } else if (ones === 4) {
      result += 'tư '
    } else if (ones === 5) {
      result += 'lăm '
    } else if (ones > 0) {
      result += DIGITS[ones] + ' '
    }
  } else if (tens === 1) {
    result += 'mười '
    if (ones === 1) {
      result += 'một '
    } else if (ones === 5) {
      result += 'lăm '
    } else if (ones > 0) {
      result += DIGITS[ones] + ' '
    }
  } else if (tens === 0 && ones > 0) {
    if (hundreds > 0 || !isFirstGroup) {
      result += 'lẻ '
    }
    if (ones === 4) {
      result += 'bốn '
    } else {
      result += DIGITS[ones] + ' '
    }
  }

  return result.trim()
}

export function numberToVietnameseWords(amount) {
  const num = Number(amount)
  if (isNaN(num) || num === 0) return 'Không đồng'
  if (num < 0) return 'Âm ' + numberToVietnameseWords(Math.abs(num))

  let n = Math.floor(num)
  const groups = []

  while (n > 0) {
    groups.push(n % 1000)
    n = Math.floor(n / 1000)
  }

  let words = ''
  for (let i = groups.length - 1; i >= 0; i--) {
    const groupVal = groups[i]
    if (groupVal === 0) continue

    const isFirstGroup = (i === groups.length - 1)
    const readGroup = readThreeDigits(groupVal, isFirstGroup)
    const unit = TIEN_VI[i]

    words += (words ? ' ' : '') + readGroup + (unit ? ' ' + unit : '')
  }

  words = words.trim()
  if (!words) return 'Không đồng'

  // Viết hoa chữ cái đầu và thêm 'đồng chẵn'
  return words.charAt(0).toUpperCase() + words.slice(1) + ' đồng chẵn.'
}
