import client, { unwrap } from './client';
import { ENDPOINTS } from '../utils/constants';

export const usersApi = {
  me: () => client.get(ENDPOINTS.USERS.ME).then(unwrap),
  updateProfile: (body) => client.put(ENDPOINTS.USERS.ME, body).then(unwrap),
  changePassword: (body) => client.put(ENDPOINTS.USERS.PASSWORD, body),
  exportAccount: () => client.get(ENDPOINTS.USERS.EXPORT).then(unwrap),
  deleteAccount: (body) => client.delete(ENDPOINTS.USERS.ME, { data: body }).then(unwrap),
};
