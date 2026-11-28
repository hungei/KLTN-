import api from './api.js'

export async function createSupportTicket({ orderId, subject, message }) {
  const { data } = await api.post('/support', {
    orderId: Number(orderId),
    subject,
    message
  })
  return data
}

export async function getMyTickets() {
  const { data } = await api.get('/support/my')
  return data
}

export async function getAllTickets() {
  const { data } = await api.get('/support/admin')
  return data
}

export async function updateTicketStatus(ticketId, status) {
  const { data } = await api.put(`/support/admin/${ticketId}/status`, { status })
  return data
}
