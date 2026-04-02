import axios from "axios";

const api = axios.create({
  baseURL: "/api",
  headers: {
    "Content-Type": "application/json",
  },
});

export function uploadReceipt(file) {
  const formData = new FormData();
  formData.append("file", file);
  return api.post("/receipts/upload", formData, {
    headers: { "Content-Type": "multipart/form-data" },
  });
}

export function getUserStats(userId) {
  return api.get(`/users/${userId}/stats`);
}

export function getOffers(storeId, date) {
  return api.get(`/offers`, { params: { store_id: storeId, date } });
}

export function getRecommendation(userId) {
  return api.get(`/recommendations/${userId}`);
}

export function getDashboard(userId) {
  return api.get(`/dashboard/${userId}`);
}

export function getStores() {
  return api.get("/stores");
}

export function createUser(username, email) {
  return api.post("/users", { username, email });
}

export default api;
