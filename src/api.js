export async function apiRequest(path, options = {}) {
  const response = await fetch(path, {
    ...options,
    headers: {
      'content-type': 'application/json',
      ...options.headers,
    },
  });
  const payload = await response.json().catch(() => ({}));
  if (!response.ok) {
    const error = new Error(payload.error || `request_failed_${response.status}`);
    error.status = response.status;
    throw error;
  }
  return payload;
}

export const getSession = () => apiRequest('/api/session');
export const listRecords = type => apiRequest(`/api/records${type ? `?type=${encodeURIComponent(type)}` : ''}`);
export const createRecord = record => apiRequest('/api/records', {method: 'POST', body: JSON.stringify(record)});
export const updateRecord = record => apiRequest(`/api/records/${encodeURIComponent(record.id)}`, {method: 'PUT', body: JSON.stringify(record)});
export const removeRecord = id => apiRequest(`/api/records/${encodeURIComponent(id)}`, {method: 'DELETE'});
export const discoverLiterature = query => apiRequest(`/api/discovery?q=${encodeURIComponent(query)}`);
export const zoteroStatus = () => apiRequest('/api/zotero/status');
export const syncZotero = () => apiRequest('/api/zotero/sync', {method: 'POST', body: '{}'});
export const investigate = input => apiRequest('/api/agent/investigate', {method: 'POST', body: JSON.stringify(input)});
