import client, { unwrap } from './client';
import { ENDPOINTS } from '../utils/constants';

export const authApi = {
  register: (body) => client.post(ENDPOINTS.AUTH.REGISTER, body).then(unwrap),
  login: (body) => client.post(ENDPOINTS.AUTH.LOGIN, body).then(unwrap),
  logout: (refreshToken) => client.post(ENDPOINTS.AUTH.LOGOUT, { refresh_token: refreshToken }),
};
