export const API = import.meta.env.VITE_API_URL ?? "http://127.0.0.1:8000/api";

async function request(path, options) {
  const res = await fetch(`${API}${path}`, options);
  let data = {};
  try { data = await res.json(); } catch { /* no JSON body */ }
  if (!res.ok) throw new Error(data.error || `Request failed (${res.status})`);
  return data;
}

export function uploadDataset(file, onProgress) {
  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest();
    xhr.open("POST", `${API}/datasets/upload/`);
    xhr.upload.onprogress = (e) => {
      if (e.lengthComputable && onProgress) onProgress(Math.round((e.loaded / e.total) * 100));
    };
    xhr.onload = () => {
      let data = {};
      try { data = JSON.parse(xhr.responseText); } catch { /* no JSON body */ }
      if (xhr.status >= 200 && xhr.status < 300) resolve(data);
      else reject(new Error(data.error || `Upload failed (${xhr.status})`));
    };
    xhr.onerror = () => reject(new Error("Can't reach the server. Check that Django is running."));
    const form = new FormData();
    form.append("file", file);
    xhr.send(form);
  });
}

export function getPreview(id) {
  return request(`/datasets/${id}/preview/`);
}

export function confirmDataset(id, payload) {
  return request(`/datasets/${id}/confirm/`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
}


export function listDatasets() {
  return request("/datasets/");
}

export function runSandbox(datasetId, code) {
  return request("/sandbox/run/", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ dataset_id: datasetId, code }),
  });
}


export function getLibrary() {
  return request("/library/");
}

export function getDataset(id) {
  return request(`/datasets/${id}/`);
}

export function updateDataset(id, payload) {
  return request(`/datasets/${id}/`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
}

export function deleteDataset(id) {
  return request(`/datasets/${id}/`, { method: "DELETE" });
}


const json = (method, body) => ({
  method,
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify(body),
});

export const listChats = () => request("/chats/");
export const getChat = (id) => request(`/chats/${id}/`);
export const createChat = (datasetIds = []) => request("/chats/", json("POST", { dataset_ids: datasetIds }));
export const updateChat = (id, payload) => request(`/chats/${id}/`, json("PATCH", payload));
export const deleteChat = (id) => request(`/chats/${id}/`, { method: "DELETE" });
export const sendMessage = (id, content) => request(`/chats/${id}/messages/`, json("POST", { content }));
export const decideStep = (chatId, stepId, decision, reply = "", excluded = []) =>
  request(`/chats/${chatId}/steps/${stepId}/decision/`, json("POST", { decision, reply, excluded }));
export const getAgentSettings = () => request("/agent/settings/");
export const updateAgentSettings = (payload) => request("/agent/settings/", json("PATCH", payload));



export const listReports = () => request("/reports/");
export const createReport = (title) => request("/reports/", json("POST", { title }));
export const getReport = (id) => request(`/reports/${id}/`);
export const updateReport = (id, payload) => request(`/reports/${id}/`, json("PATCH", payload));
export const deleteReport = (id) => request(`/reports/${id}/`, { method: "DELETE" });
export const addReportItem = (id, payload) => request(`/reports/${id}/items/`, json("POST", payload));
export const updateReportItem = (id, itemId, payload) => request(`/reports/${id}/items/${itemId}/`, json("PATCH", payload));
export const deleteReportItem = (id, itemId) => request(`/reports/${id}/items/${itemId}/`, { method: "DELETE" });
export const reorderReport = (id, ids) => request(`/reports/${id}/reorder/`, json("POST", { ids }));
export const reportExportUrl = (id, format) => `${API}/reports/${id}/export/${format}/`;
export const detectPaste = (text, html = "") => request("/datasets/paste/detect/", json("POST", { text, html }));
export const savePasted = (payload) => request("/datasets/paste/", json("POST", payload));
export function detectDocument(file) {
  const form = new FormData();
  form.append("file", file);
  return request("/datasets/document/tables/", { method: "POST", body: form });
}

export const datasetExportUrl = (id, version, format, masked = false) =>
  `${API}/datasets/${id}/export/${version}/${format}/${masked ? "?masked=1" : ""}`;