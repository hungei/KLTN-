import { requestJson } from './api.js'

export async function login(email, password) {
  const { data } = await requestJson('post', '/auth/login', { data: { email, password } })
  return data
}

export async function register(payload) {
  const { data } = await requestJson('post', '/auth/register', { data: payload })
  return data
}

export async function me() {
  const { data } = await requestJson('get', '/auth/me')
  return data
}
export const getMe = me

export async function updateProfile(payload) {
  const { data } = await requestJson('put', '/auth/profile', { data: payload })
  return data
}

export async function changePassword(payload) {
  const { data } = await requestJson('put', '/auth/change-password', { data: payload })
  return data
}

export async function logoutServer() {
  const { data } = await requestJson('post', '/auth/logout')
  return data
}
