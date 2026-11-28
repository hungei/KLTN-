import React, { useState, useEffect } from 'react'
import {
  ShieldCheck, Search, Filter, RefreshCw,
  Clock, CheckCircle2, AlertCircle, XCircle, Loader2
} from 'lucide-react'
import { getAllTickets, updateTicketStatus } from '../../services/support.service.js'
import { useToast } from '../../context/ToastContext.jsx'
import { AdminLayout } from './Dashboard.jsx'

const STATUS_MAP = {
  pending: { label: 'Chờ xử lý', cls: 'badge badge-warning' },
  processing: { label: 'Đang xử lý', cls: 'badge badge-brand' },
  resolved: { label: 'Đã giải quyết', cls: 'badge badge-success' },
  rejected: { label: 'Từ chối', cls: 'badge badge-danger' },
}

export default function ManageSupport() {
  const { addToast } = useToast()
  const [tickets, setTickets] = useState([])
  const [loading, setLoading] = useState(true)
  const [filterStatus, setFilterStatus] = useState('all')
  const [search, setSearch] = useState('')
  const [updatingId, setUpdatingId] = useState(null)

  const fetchTickets = async () => {
    setLoading(true)
    try {
      const data = await getAllTickets()
      setTickets(Array.isArray(data) ? data : [])
    } catch (err) {
      addToast('Không thể tải danh sách yêu cầu hỗ trợ', 'error')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    fetchTickets()
  }, [])

  const handleStatusChange = async (ticketId, newStatus) => {
    setUpdatingId(ticketId)
    try {
      await updateTicketStatus(ticketId, newStatus)
      setTickets((prev) =>
        prev.map((t) => (t.id === ticketId ? { ...t, status: newStatus } : t))
      )
      addToast('Cập nhật trạng thái thành công', 'success')
    } catch (err) {
      addToast('Cập nhật trạng thái thất bại', 'error')
    } finally {
      setUpdatingId(null)
    }
  }

  const filteredTickets = tickets.filter((t) => {
    const matchStatus = filterStatus === 'all' || t.status === filterStatus
    const term = search.toLowerCase()
    const matchSearch =
      !term ||
      String(t.id).includes(term) ||
      String(t.order_id || t.orderId || '').includes(term) ||
      (t.user_name || '').toLowerCase().includes(term) ||
      (t.subject || '').toLowerCase().includes(term) ||
      (t.message || '').toLowerCase().includes(term)
    return matchStatus && matchSearch
  })

  const pendingCount = tickets.filter(t => t.status === 'pending').length
  const processingCount = tickets.filter(t => t.status === 'processing').length
  const resolvedCount = tickets.filter(t => t.status === 'resolved').length

  return (
    <AdminLayout>
      <div className='space-y-6'>
        <div className='flex flex-wrap items-center justify-between gap-4'>
          <div>
            <h1 className='text-2xl font-black text-slate-900 dark:text-white'>Quản lý Yêu cầu Đổi trả & Bảo hành</h1>
            <p className='text-xs text-slate-500 dark:text-slate-400 mt-1'>
              Tiếp nhận, xử lý và cập nhật tiến độ yêu cầu bảo hành, đổi mới 1 đổi 1 của khách hàng.
            </p>
          </div>
          <button
            onClick={fetchTickets}
            className='btn btn-outline btn-sm flex items-center gap-1.5'
          >
            <RefreshCw className={`h-4 w-4 ${loading ? 'animate-spin' : ''}`} /> Làm mới
          </button>
        </div>

        {/* Stats */}
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          <div className="card p-4 bg-white dark:bg-[#111624] border border-slate-200 dark:border-slate-800">
            <p className="text-xs font-semibold uppercase text-slate-500 dark:text-slate-400">Chờ Xử Lý</p>
            <p className="text-2xl font-bold text-amber-500 mt-1">{pendingCount}</p>
          </div>
          <div className="card p-4 bg-white dark:bg-[#111624] border border-slate-200 dark:border-slate-800">
            <p className="text-xs font-semibold uppercase text-slate-500 dark:text-slate-400">Đang Tiếp Nhận</p>
            <p className="text-2xl font-bold text-brand dark:text-indigo-400 mt-1">{processingCount}</p>
          </div>
          <div className="card p-4 bg-white dark:bg-[#111624] border border-slate-200 dark:border-slate-800">
            <p className="text-xs font-semibold uppercase text-slate-500 dark:text-slate-400">Đã Xử Lý Xong</p>
            <p className="text-2xl font-bold text-emerald-600 dark:text-emerald-400 mt-1">{resolvedCount}</p>
          </div>
        </div>
      </div>

      {/* Filter and Search Bar */}
      <div className='card p-4 flex flex-wrap items-center justify-between gap-4 bg-white dark:bg-[#111624] border border-slate-200 dark:border-slate-800'>
        <div className='flex items-center gap-2 flex-1 min-w-[240px] max-w-md'>
          <div className='relative w-full'>
            <Search className='absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-slate-400' />
            <input
              type='text'
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder='Tìm theo mã ticket, mã đơn, tên khách...'
              className='input pl-9 text-xs py-2 w-full'
            />
          </div>
        </div>

        <div className='flex items-center gap-2 text-xs'>
          <Filter className='h-4 w-4 text-slate-400' />
          <span className='font-semibold text-slate-500 dark:text-slate-400'>Trạng thái:</span>
          <select
            value={filterStatus}
            onChange={(e) => setFilterStatus(e.target.value)}
            className='input py-1.5 px-3 text-xs'
          >
            <option value='all'>Tất cả</option>
            <option value='pending'>Chờ xử lý</option>
            <option value='processing'>Đang xử lý</option>
            <option value='resolved'>Đã giải quyết</option>
            <option value='rejected'>Từ chối</option>
          </select>
        </div>
      </div>

      {/* Tickets Table */}
      <div className='card overflow-hidden border border-slate-200 dark:border-slate-800 bg-white dark:bg-[#111624]'>
        {loading ? (
          <div className='p-12 text-center text-xs text-slate-500 dark:text-slate-400 flex items-center justify-center gap-2'>
            <Loader2 className='h-5 w-5 animate-spin text-brand' /> Đang tải danh sách yêu cầu...
          </div>
        ) : filteredTickets.length === 0 ? (
          <div className='p-12 text-center text-xs text-slate-500 dark:text-slate-400'>
            Không tìm thấy yêu cầu hỗ trợ nào phù hợp.
          </div>
        ) : (
          <div className='overflow-x-auto'>
            <table className='w-full text-left text-xs md:text-sm'>
              <thead className='bg-slate-50 dark:bg-slate-900/70 border-b border-slate-200 dark:border-slate-800 text-slate-500 dark:text-slate-400 font-semibold'>
                <tr>
                  <th className='py-3.5 px-4'>Mã Ticket</th>
                  <th className='py-3.5 px-4'>Khách hàng</th>
                  <th className='py-3.5 px-4'>Mã Đơn</th>
                  <th className='py-3.5 px-4'>Loại yêu cầu</th>
                  <th className='py-3.5 px-4 max-w-xs'>Chi tiết sự cố</th>
                  <th className='py-3.5 px-4'>Trạng thái</th>
                  <th className='py-3.5 px-4 text-right'>Hành động</th>
                </tr>
              </thead>
              <tbody className='divide-y divide-slate-100 dark:divide-slate-800'>
                {filteredTickets.map((t) => {
                  const meta = STATUS_MAP[t.status] || { label: t.status || 'Chờ xử lý', cls: 'badge badge-warning' }
                  return (
                    <tr key={t.id} className='hover:bg-slate-50/70 dark:hover:bg-slate-800/40 transition-colors'>
                      <td className='py-3.5 px-4 font-mono font-bold text-slate-900 dark:text-white'>#{t.id}</td>
                      <td className='py-3.5 px-4 font-semibold text-slate-900 dark:text-white'>{t.user_name || 'Khách hàng'}</td>
                      <td className='py-3.5 px-4 font-mono text-brand dark:text-indigo-400 font-semibold'>#{t.order_id || t.orderId}</td>
                      <td className='py-3.5 px-4 font-medium text-slate-900 dark:text-slate-200'>{t.subject}</td>
                      <td className='py-3.5 px-4 text-slate-500 dark:text-slate-400 max-w-xs line-clamp-2 text-xs'>
                        {t.message}
                      </td>
                      <td className='py-3.5 px-4'>
                        <span className={meta.cls}>{meta.label}</span>
                      </td>
                      <td className='py-3.5 px-4 text-right'>
                        <select
                          disabled={updatingId === t.id}
                          value={t.status || 'pending'}
                          onChange={(e) => handleStatusChange(t.id, e.target.value)}
                          className='input py-1 px-2 text-xs cursor-pointer'
                        >
                          <option value='pending'>Chờ xử lý</option>
                          <option value='processing'>Đang xử lý</option>
                          <option value='resolved'>Đã giải quyết</option>
                          <option value='rejected'>Từ chối</option>
                        </select>
                      </td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </AdminLayout>
  )
}
