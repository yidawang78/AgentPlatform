/* eslint-disable @typescript-eslint/no-explicit-any */
import axios, { AxiosRequestConfig } from 'axios';
import * as endpoints from './api-endpoints';
import { setTokenHeader } from './headers-helpers';
import type * as t from './types';


const customAxios = axios.create({
  baseURL: import.meta.env.BASE_URL
  // 配置
});

async function _get<T>(url: string, options?: AxiosRequestConfig): Promise<T> {
  const response = await customAxios.get(url, { ...options });
  return response.data;
}

async function _getResponse<T>(url: string, options?: AxiosRequestConfig): Promise<T> {
  return await customAxios.get(url, { ...options });
}

async function _post(url: string, data?: any) {
  const response = await customAxios.post(url, JSON.stringify(data), {
    headers: { 'Content-Type': 'application/json' },
  });
  return response.data;
}

async function _postMultiPart(url: string, formData: FormData, options?: AxiosRequestConfig) {
  const response = await customAxios.post(url, formData, {
    ...options,
    headers: { 'Content-Type': 'multipart/form-data' },
  });
  return response.data;
}

async function _postTTS(url: string, formData: FormData, options?: AxiosRequestConfig) {
  const response = await customAxios.post(url, formData, {
    ...options,
    headers: { 'Content-Type': 'multipart/form-data' },
    responseType: 'arraybuffer',
  });
  return response.data;
}

async function _put(url: string, data?: any) {
  const response = await customAxios.put(url, JSON.stringify(data), {
    headers: { 'Content-Type': 'application/json' },
  });
  return response.data;
}

async function _delete<T>(url: string): Promise<T> {
  const response = await customAxios.delete(url);
  return response.data;
}

async function _deleteWithOptions<T>(url: string, options?: AxiosRequestConfig): Promise<T> {
  const response = await customAxios.delete(url, { ...options });
  return response.data;
}

async function _patch(url: string, data?: any) {
  const response = await customAxios.patch(url, JSON.stringify(data), {
    headers: { 'Content-Type': 'application/json' },
  });
  return response.data;
}

const refreshToken = (retry?: boolean): Promise<t.TRefreshTokenResponse | undefined> =>
  _post(endpoints.refreshToken(retry));

const dispatchTokenUpdatedEvent = (token: string) => {
  setTokenHeader(token);
  window.dispatchEvent(new CustomEvent('tokenUpdated', { detail: token }));
};

customAxios.interceptors.response.use(
  (response) => {
    if (response.data.status_code === 403) {
      localStorage.setItem('ERROR_REQUEST_PATH', response.config.url || '')
      location.href = `${__APP_ENV__.BASE_URL}/c/new?error=11403`;
    }
    return response;
  },
  async (error) => {
    const originalRequest = error.config;
    if (!error.response) {
      return Promise.reject(error);
    }

    if (originalRequest.url?.includes('/api/auth/2fa') === true) {
      return Promise.reject(error);
    }
    if (originalRequest.url?.includes('/api/auth/logout') === true) {
      return Promise.reject(error);
    }

    if (error.response.status === 401 && !originalRequest._retry) {
      console.warn('401 error, refreshing token');
      originalRequest._retry = true;

      if (import.meta.env.MODE === 'production') {
        localStorage.setItem('LOGIN_PATHNAME', location.pathname)
        location.href = `${location.origin}/${__APP_ENV__.BISHENG_HOST}?from=workspace`
      }
      // } else {
      //   if (location.pathname.indexOf('login') === -1) {
      //     // location.href = '/workspace/login';
      //   }
      // }
      // location.href = '/'

      // if (isRefreshing) {
      //   try {
      //     const token = await new Promise((resolve, reject) => {
      //       failedQueue.push({ resolve, reject });
      //     });
      //     // originalRequest.headers['Authorization'] = 'Bearer ' + token;
      //     return await customAxios(originalRequest);
      //   } catch (err) {
      //     return Promise.reject(err);
      //   }
      // }

      // isRefreshing = true;

      // Refresh-token retry is disabled in this build; keep the 401 path as a redirect/reject.
    }

    return Promise.reject(error);
  },
);

export default {
  get: _get,
  getResponse: _getResponse,
  post: _post,
  postMultiPart: _postMultiPart,
  postTTS: _postTTS,
  put: _put,
  delete: _delete,
  deleteWithOptions: _deleteWithOptions,
  patch: _patch,
  refreshToken,
  dispatchTokenUpdatedEvent,
};
