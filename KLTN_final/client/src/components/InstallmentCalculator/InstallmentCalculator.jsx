import React, { useState } from 'react';
import { formatPrice } from '../../utils/formatPrice';

export default function InstallmentCalculator({ price }) {
  const [prepayPercent, setPrepayPercent] = useState(0.3);
  const [termMonths, setTermMonths] = useState(6);
  const interestRate = 0.01;

  // Làm tròn số tiền trả trước chuẩn đơn vị tiền tệ VND (không để số lẻ thập phân)
  const numericPrice = Number(price || 0);
  const prepayAmount = Math.round(numericPrice * prepayPercent);
  const loanAmount = Math.max(0, numericPrice - prepayAmount);
  const monthlyPrincipal = loanAmount / termMonths;
  const monthlyInterest = loanAmount * interestRate;
  const monthlyPayment = Math.round(monthlyPrincipal + monthlyInterest);

  return (
    <div className='card p-5 mt-4 border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900'>
      <h3 className='font-bold mb-4 text-slate-900 dark:text-white flex items-center gap-2'>
        Ước tính trả góp
      </h3>

      <div className='mb-4'>
        <p className='text-xs font-semibold text-slate-500 dark:text-slate-400 mb-2'>Tỷ lệ trả trước</p>
        <div className='flex gap-2'>
          {[0.3, 0.5, 0.7].map(p => (
            <button key={p} onClick={() => setPrepayPercent(p)}
              className={`btn btn-sm flex-1 ${prepayPercent === p ? 'btn-primary' : 'btn-outline'}`}>
              {p * 100}%
            </button>
          ))}
        </div>
      </div>

      <div className='mb-4'>
        <p className='text-xs font-semibold text-slate-500 dark:text-slate-400 mb-2'>Kỳ hạn (Tháng)</p>
        <div className='flex gap-2'>
          {[6, 9, 12].map(m => (
            <button key={m} onClick={() => setTermMonths(m)}
              className={`btn btn-sm flex-1 ${termMonths === m ? 'btn-primary' : 'btn-outline'}`}>
              {m} Tháng
            </button>
          ))}
        </div>
      </div>

      <div className='text-sm mt-3 border-t border-slate-200 dark:border-slate-800 pt-4 space-y-2'>
        <div className='flex justify-between'>
          <span className='text-slate-500 dark:text-slate-400'>Giá sản phẩm:</span>
          <span className='font-medium text-slate-900 dark:text-white'>{formatPrice(price)}</span>
        </div>
        <div className='flex justify-between'>
          <span className='text-slate-500 dark:text-slate-400'>Cần trả trước ({prepayPercent * 100}%):</span>
          <span className='font-medium text-slate-900 dark:text-white'>{formatPrice(prepayAmount)}</span>
        </div>
        <div className='flex justify-between items-center mt-2 pt-2 border-t border-dashed border-slate-200 dark:border-slate-800'>
          <span className='font-semibold text-slate-900 dark:text-white'>Góp mỗi tháng:</span>
          <span className='text-brand dark:text-cyan-400 text-xl font-black'>{formatPrice(monthlyPayment)}</span>
        </div>
      </div>
    </div>
  );
}
