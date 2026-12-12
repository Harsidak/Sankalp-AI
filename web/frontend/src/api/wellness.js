import client, { unwrap } from './client';
import { ENDPOINTS } from '../utils/constants';

export const checkinApi = {
  list: (params) => client.get(ENDPOINTS.CHECKINS.ROOT, { params }).then(unwrap),
  streak: () => client.get(ENDPOINTS.CHECKINS.STREAK).then(unwrap),
  save: (body) => client.post(ENDPOINTS.CHECKINS.ROOT, body).then(unwrap),
  remove: (id) => client.delete(ENDPOINTS.CHECKINS.ONE(id)),
};

export const journalApi = {
  // indexes: null sends tag_ids=a&tag_ids=b, the repeated form FastAPI reads, not tag_ids[]=a.
  list: (params) =>
    client
      .get(ENDPOINTS.JOURNAL.ROOT, { params, paramsSerializer: { indexes: null } })
      .then((response) => {
        const { data, total, total_pages } = response.data;
        return { items: data, total, totalPages: total_pages };
      }),
  create: (body) => client.post(ENDPOINTS.JOURNAL.ROOT, body).then(unwrap),
  update: (id, body) => client.put(ENDPOINTS.JOURNAL.ONE(id), body).then(unwrap),
  remove: (id) => client.delete(ENDPOINTS.JOURNAL.ONE(id)),
};

export const habitApi = {
  list: (params) => client.get(ENDPOINTS.HABITS.ROOT, { params }).then(unwrap),
  create: (body) => client.post(ENDPOINTS.HABITS.ROOT, body).then(unwrap),
  update: (id, body) => client.patch(ENDPOINTS.HABITS.ONE(id), body).then(unwrap),
  remove: (id) => client.delete(ENDPOINTS.HABITS.ONE(id)),
  toggle: (id, body = {}) => client.post(ENDPOINTS.HABITS.LOG(id), body).then(unwrap),
};

export const tagApi = {
  list: () => client.get(ENDPOINTS.TAGS.ROOT).then(unwrap),
  create: (body) => client.post(ENDPOINTS.TAGS.ROOT, body).then(unwrap),
  remove: (id) => client.delete(ENDPOINTS.TAGS.ONE(id)),
};

export const dashboardApi = {
  summary: (days = 30) => client.get(ENDPOINTS.DASHBOARD, { params: { days } }).then(unwrap),
};

export const insightsApi = {
  summary: (days = 30) => client.get(ENDPOINTS.INSIGHTS, { params: { days } }).then(unwrap),
};
