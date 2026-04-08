import axios from 'axios';

const API_BASE = 'http://localhost:8000/api/v1';

// Internal instance not exported to avoid build conflicts
const apiClient = axios.create({
  baseURL: API_BASE,
  headers: {
    'Content-Type': 'application/json'
  }
});



// Named exports for specific data fetching
export const getDashboardStats = () => apiClient.get('/dashboard/stats').then(res => res.data);
export const getAllocationHistory = (params: string) => apiClient.get(`/allocations/history?${params}`).then(res => res.data);
export const getRegulations = () => apiClient.get('/dgca/regulations').then(res => res.data);
export const getPilots = (params: string) => apiClient.get(`/pilots/?${params}`).then(res => res.data);
export const getSimulationStatus = () => apiClient.get('/simulation/status').then(res => res.data);
export const toggleSimulation = (active: boolean) => apiClient.post(`/simulation/toggle?active=${active}`).then(res => res.data);

export const submitNLQuery = (query: string) => 
  apiClient.post('/nl-query/', { query, max_results: 20 }).then(res => res.data);

export const findPilotsForFlight = (flightIdentifier: number | string, justify = true, recalculateRisk = false) => 
  apiClient.post(`/allocations/find-pilots?flight_identifier=${flightIdentifier}&justify=${justify}&recalculate_risk=${recalculateRisk}`).then(res => res.data);

export const suggestPilot = (pilotId: number, flightId: number, justification: string) =>
  apiClient.post('/allocations/suggest', {
    pilot_id: pilotId,
    flight_id: flightId,
    managed_by: 1,
    justification
  }).then(res => res.data);

export const approveSuggestion = (allocationId: number) =>
  apiClient.post(`/allocations/approve/${allocationId}`, { approved_by: 1, approval_notes: "Approved via Chat UI" }).then(res => res.data);

export const declineSuggestion = (allocationId: number, reason: string) =>
  apiClient.post(`/allocations/decline/${allocationId}`, { declined_by: 1, reason }).then(res => res.data);
